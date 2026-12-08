#!/usr/bin/env python3
"""Run the project's JMeter test plan safely and record the run (the JMeter counterpart of tools/runk6.py).
Usage: python tools/runjmeter.py <project_dir> --profile smoke|load [--vus N] [--ramp-up 30s] [--steady 3m] [--ramp-down 30s]
                                 [--force-step] [--env NAME] [--open]
Writes projects/<client>/<app>/runs/<run-id>/{run.json, summary.json, results.jtl, jmeter-output.txt, jmeter.log} (+ monitoring.json, report.html).
summary.json uses the k6 summary-export layout and metric names, so tools/report.py and tools/clientpack.py read JMeter and k6 runs alike.
Guards (shared with runk6.py): jmetercheck must pass; target and limits come from environments.yaml (active environment or --env); runs on an
environment whose authorisation is not_confirmed are refused; a passed smoke run is needed before load; first load run max 5 users, later at most
2x the highest passed load run (unless --force-step); max_vus and max_run_minutes of the environment are hard caps.
JMeter has no thresholds, so this tool applies them: while the run is in progress it reads results.jtl and stops JMeter (StopTestNow) on the first
429/503 response, or when an abort rule of jmeter/requirement-map.yaml is crossed after its delay (load only); after the run it judges the
requirement thresholds. Outcomes as runk6: passed | thresholds_failed | aborted_by_threshold | error.
Requires PyYAML and JMeter 5.x (jmeter on PATH, or JMETER_BIN).
"""
import sys, os, re, csv, io, json, time, shutil, socket, threading, subprocess, collections, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runk6, jmetercheck
from doctor import jmeter_version
from runk6 import secs, utcnow, iso

STD_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE"}
SMOKE_RULES = [("checks", "rate==1"), ("http_req_failed", "rate==0")]
BLOCKED_RULE = ("blocked_responses", "count<1")
BLOCKED_CODES = ("429", "503")
SMOKE_SECONDS = 120
RULE = re.compile(r"(p\(\d+(?:\.\d+)?\)|rate|count|avg|med|max|min)(<=|>=|==|<|>)([\d.]+)")
OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, "==": lambda a, b: a == b, ">=": lambda a, b: a >= b, ">": lambda a, b: a > b}
SAVE = {"output_format": "csv", "print_field_names": "true", "autoflush": "true", "timestamp_format": "ms", "thread_counts": "true", "url": "true",
        "response_data": "false", "response_data.on_error": "false", "samplerData": "false", "requestHeaders": "false", "responseHeaders": "false"}

def pct(v, p):
    """Percentile of a sorted list, with linear interpolation between ranks."""
    if len(v) == 1: return float(v[0])
    k = (len(v) - 1) * p / 100; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)

def trend(vals):
    v = sorted(vals)
    return {"avg": sum(v) / len(v), "min": v[0], "med": pct(v, 50), "max": v[-1], "p(90)": pct(v, 90), "p(95)": pct(v, 95), "p(99)": pct(v, 99)}

def parse_row(r):
    n = lambda k: int(float(r.get(k) or 0))
    return {"ts": n("timeStamp"), "elapsed": n("elapsed"), "label": r.get("label") or "", "code": (r.get("responseCode") or "").strip(),
            "message": r.get("responseMessage") or "", "success": (r.get("success") or "").lower() == "true", "failure": r.get("failureMessage") or "",
            "threads": n("allThreads"), "bytes": n("bytes"), "sent": n("sentBytes")}

class JtlReader:
    """Reads results.jtl (CSV with a header line) incrementally, also while JMeter is still writing it."""
    def __init__(self, path): self.path, self.pos, self.head, self.rows, self.rest = path, 0, None, [], ""
    def read(self):
        if not os.path.exists(self.path): return self.rows
        with open(self.path, "rb") as f:
            f.seek(self.pos); chunk = f.read(); self.pos = f.tell()
        text = self.rest + chunk.decode("utf-8", errors="replace"); cut = text.rfind("\n")
        if cut < 0: self.rest = text; return self.rows
        self.rest = text[cut + 1:]
        for rec in csv.reader(io.StringIO(text[:cut + 1])):
            if not rec: continue
            if self.head is None: self.head = rec; continue
            try: self.rows.append(parse_row(dict(zip(self.head, rec))))
            except ValueError: continue
        return self.rows

def is_setup(label): return label.lower().startswith("setup")

def build_metrics(rows, tx_ids, profile):
    """k6-style metrics from JTL rows. Rows labelled with a BRD transaction id are Transaction Controller samples; all others are requests."""
    M = {}
    if not rows: return M
    tx = [r for r in rows if r["label"] in tx_ids]; req = [r for r in rows if r["label"] not in tx_ids]
    t0 = min(r["ts"] for r in rows); t1 = max(r["ts"] + r["elapsed"] for r in rows); dur = max((t1 - t0) / 1000, 0.001)
    cnt = lambda n: {"count": n, "rate": n / dur}
    if tx: M["transaction_duration"] = trend([r["elapsed"] for r in tx])
    for t in sorted({r["label"] for r in tx}): M[f"transaction_duration{{transaction:{t}}}"] = trend([r["elapsed"] for r in tx if r["label"] == t])
    if req:
        n = len(req); failed = sum(1 for r in req if not r["success"])
        M["http_req_duration"] = trend([r["elapsed"] for r in req]); M["http_reqs"] = cnt(n)
        M["http_req_failed"] = {"value": failed / n, "passes": failed, "fails": n - failed}
        M["checks"] = {"value": (n - failed) / n, "passes": n - failed, "fails": failed}
        for a in sorted({r["label"] for r in req if not is_setup(r["label"])}):
            ar = [r["elapsed"] for r in req if r["label"] == a]
            M[f"http_req_duration{{api:{a}}}"] = trend(ar); M[f"http_reqs{{api:{a}}}"] = cnt(len(ar))
    M["blocked_responses"] = cnt(sum(1 for r in req if r["code"] in BLOCKED_CODES))
    per_tx = collections.Counter(r["label"] for r in tx)
    M["iterations"] = cnt(len(tx) if profile == "load" else (min(per_tx.values()) if per_tx else 0))   # load: one transaction per iteration; smoke: all of them
    th = [r["threads"] for r in rows]; M["vus_max"] = {"value": max(th), "min": min(th), "max": max(th)}
    M["data_received"] = cnt(sum(r["bytes"] for r in req)); M["data_sent"] = cnt(sum(r["sent"] for r in req))
    return M

def crossed(M, metric, thr):
    """True if the threshold is crossed, False if it holds, None if the metric has no data."""
    m = RULE.fullmatch(str(thr).replace(" ", "")); v = M.get(metric)
    if not m or v is None: return None
    val = v.get("value") if m.group(1) == "rate" else v.get(m.group(1))
    return None if val is None else not OPS[m.group(2)](val, float(m.group(3)))

def checks_group(rows, tx_ids):
    """root_group.checks in the k6 layout: one entry per failure reason, so the report can name what failed."""
    req = [r for r in rows if r["label"] not in tx_ids]
    reasons = collections.Counter((r["failure"] or r["message"] or f"HTTP {r['code']}").strip()[:160] for r in req if not r["success"])
    return {n: {"name": n, "path": "::" + n, "passes": len(req) - c, "fails": c} for n, c in reasons.items()}

def summarise(rows, tx_ids, profile, rules):
    M = build_metrics(rows, tx_ids, profile)
    for metric, thr in rules:
        c = crossed(M, metric, thr)
        if c is not None: M[metric].setdefault("thresholds", {})[str(thr).replace(" ", "")] = c
    return {"engine": "jmeter", "root_group": {"name": "", "path": "", "checks": checks_group(rows, tx_ids), "groups": {}}, "metrics": M}

class Watch(threading.Thread):
    """Reads results.jtl during the run and stops JMeter on a block (429/503), a crossed abort rule (load only), or when it overruns."""
    def __init__(self, reader, tx_ids, profile, abort, limit_s, stop):
        super().__init__(daemon=True); self.reader, self.tx_ids, self.profile, self.abort, self.limit_s, self.stop = reader, tx_ids, profile, abort, limit_s, stop
        self.t0, self.done, self.reason, self.kind = time.time(), threading.Event(), "", ""
    def run(self):
        while not self.done.wait(2): self.check()
    def check(self):
        M = build_metrics(self.reader.read(), self.tx_ids, self.profile); el = time.time() - self.t0
        b = int((M.get("blocked_responses") or {}).get("count") or 0)
        if b: self.fire("abort", f"{b} blocked or throttled response(s) (HTTP 429/503)"); return
        if self.profile == "load":
            for r in self.abort:
                d = str(r.get("delay") or "0s")
                if el >= (secs(d) if re.fullmatch(r"\d+(s|m)", d) else 0) and crossed(M, r.get("metric"), r.get("threshold")):
                    self.fire("abort", f"abort rule {r.get('metric')} {r.get('threshold')} crossed after {el:.0f}s"); return
        if el > self.limit_s: self.fire("timeout", f"JMeter was still running {el:.0f}s after the start, past the planned {self.limit_s - 120}s; it was stopped")
    def fire(self, kind, reason):
        if self.done.is_set(): return
        self.kind, self.reason = kind, reason; print(f"\nSTOPPING: {reason}", flush=True); self.stop(); self.done.set()

def stop_jmeter(p, port):
    """Ask JMeter to stop now through its shutdown port; terminate the process if it is still running 30 s later."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sendto(b"StopTestNow", ("127.0.0.1", port)); s.close()
    except OSError: pass
    t = threading.Timer(30, lambda: p.poll() is None and p.terminate()); t.daemon = True; t.start()

def java_pid(pid, wait=10):
    """The java process under the jmeter launcher script (the launcher does not exec java), so CPU sampling measures JMeter itself."""
    end = time.time() + wait
    while time.time() < end:
        try: out = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,comm="], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError): return pid
        kids = collections.defaultdict(list); comm = {}
        for ln in out.splitlines():
            f = ln.split(None, 2)
            if len(f) == 3 and f[0].isdigit() and f[1].isdigit(): kids[int(f[1])].append(int(f[0])); comm[int(f[0])] = f[2]
        todo = [pid]
        while todo:
            c = todo.pop()
            if c != pid and "java" in os.path.basename(comm.get(c, "")): return c
            todo += kids.get(c, [])
        time.sleep(0.5)
    return pid

def first_error(path):
    try:
        for ln in open(path, encoding="utf-8", errors="replace"):
            if " ERROR " in ln: return re.sub(r"^\S+ \S+ ERROR \S+: ", "", ln.strip())[:220]
    except OSError: pass
    return ""

def notes_for(a, brd, cat, tx_ids):
    out = ["Blocked or throttled responses are counted from HTTP status 429 and 503; JMeter's results file has no response headers, so a CDN or WAF block page with another status is counted as a failed request only."]
    if a.profile == "load" and secs(a.ramp_down) > 0:
        out.append(f"JMeter's standard Thread Group has no ramp-down: all users stopped together at the end of the steady phase (the requested ramp-down of {a.ramp_down} was not applied).")
    par = sorted({f.get("transaction") for f in (cat.get("flows") or []) if f.get("transaction") in tx_ids and f.get("parallel")})
    if par: out.append(f"Calls the browser makes in parallel ({', '.join(par)}) are sent one after another by JMeter, so those transaction times are an upper bound.")
    return out

def main():
    a = runk6.parse_args(__doc__); d = a.project.rstrip("/")
    jm = os.environ.get("JMETER_BIN") or shutil.which("jmeter")
    if not jm: sys.exit("JMeter is not installed. Tell the user; on macOS the command is: brew install jmeter (run it only with the user's approval).")
    chk = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "jmetercheck.py"), d], capture_output=True, text=True)
    if chk.returncode != 0: sys.exit("jmetercheck failed, not running:\n" + chk.stdout)
    ename, env, auth, base, cap_vus, vus = runk6.guard(d, a)
    ver = jmeter_version(jm)
    brd = yaml.safe_load(open(os.path.join(d, "brd.yaml"), encoding="utf-8")) or {}
    cat = yaml.safe_load(open(os.path.join(d, "api-catalogue.yaml"), encoding="utf-8")) or {}
    tx_ids = {t.get("id") for t in (brd.get("transactions") or []) if t.get("id")}
    req_map, abort = jmetercheck.read_map(d)
    rid = f"{utcnow().strftime('%Y%m%dT%H%M%SZ')}-{ename}-{a.profile}-{vus}vu"
    rd = os.path.join(d, "runs", rid); os.makedirs(rd)
    jtl, jlog = os.path.join(rd, "results.jtl"), os.path.join(rd, "jmeter.log")
    planned = secs(a.ramp_up) + secs(a.steady) if a.profile == "load" else SMOKE_SECONDS
    methods = sorted({str(x.get("method") or "").upper() for x in (cat.get("apis") or [])} - STD_METHODS - {""})
    cmd = [jm, "-n", "-t", os.path.join(d, jmetercheck.SCRIPT), "-l", jtl, "-j", jlog, f"-JBASE_URL={base}", f"-JPROFILE={a.profile}",
           f"-JVUS={min(vus, cap_vus)}", f"-JRAMP_UP={secs(a.ramp_up)}", f"-JDURATION={secs(a.ramp_up) + secs(a.steady)}"]
    cmd += [f"-Jjmeter.save.saveservice.{k}={v}" for k, v in SAVE.items()]
    if methods: cmd.append("-Jhttpsampler.user_defined_methods=" + ",".join(methods))
    mon_cfg, mon_src, mon_status, mon_note = runk6.monitoring_preflight(env); sampler = None
    print(f"Run {rid} -> {ename} {base}  ({a.profile}, {vus} user(s), JMeter), authorisation: {auth}"); start = utcnow()
    out = open(os.path.join(rd, "jmeter-output.txt"), "w", encoding="utf-8")
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    port = {"n": 4445}
    reader = JtlReader(jtl)
    watch = Watch(reader, tx_ids, a.profile, abort, planned + 120, lambda: stop_jmeter(p, port["n"])); watch.start()
    if mon_status == "ready":
        import monitor; sampler = monitor.DockerSampler(mon_cfg.get("containers") or [], mon_cfg.get("interval_seconds", 5), pid=java_pid(p.pid), label="JMeter (load generator)").start()
    for line in p.stdout:
        m = re.search(r"StopTestNow.*on port (\d+)", line)
        if m: port["n"] = int(m.group(1))
        print(line, end=""); out.write(line)
    rc = p.wait(); end = utcnow(); out.close(); watch.done.set(); watch.join(timeout=10)
    mon_samples, mon_status, mon_note = runk6.monitoring_finish(sampler, a, rd, mon_status, mon_note)
    rows = reader.read()
    rules = (SMOKE_RULES if a.profile == "smoke" else [(m.get("metric"), m.get("threshold")) for m in req_map + abort]) + [BLOCKED_RULE]
    summ = summarise(rows, tx_ids, a.profile, rules)
    if rows: json.dump(summ, open(os.path.join(rd, "summary.json"), "w"), indent=1)
    reqs = [r for r in rows if r["label"] not in tx_ids and not is_setup(r["label"])]
    setup_fail = next((r for r in rows if is_setup(r["label"]) and not r["success"]), None)
    missing = sorted(tx_ids - {r["label"] for r in rows}) if a.profile == "smoke" else []
    detail = ""
    if watch.kind == "abort": outcome = "aborted_by_threshold"
    elif watch.kind == "timeout": outcome, detail = "error", watch.reason
    elif rc != 0: outcome, detail = "error", f"JMeter exited with code {rc}" + (f": {first_error(jlog)}" if first_error(jlog) else "")
    elif setup_fail: outcome, detail = "error", f"setup call '{setup_fail['label']}' failed: {(setup_fail['failure'] or setup_fail['message']).strip()} (status {setup_fail['code']})"
    elif not reqs: outcome, detail = "error", first_error(jlog) or "JMeter recorded no requests"
    elif missing: outcome, detail = "error", f"the smoke run did not execute transaction(s) {', '.join(missing)}; check the If Controllers and the PROFILE switch"
    elif any(True in (v.get("thresholds") or {}).values() for v in summ["metrics"].values()): outcome = "thresholds_failed"
    else: outcome = "passed"
    run = {"run_id": rid, "engine": "jmeter", "profile": a.profile, "vus": vus, "ramp_up": a.ramp_up, "steady": a.steady, "ramp_down": "0s" if a.profile == "load" else a.ramp_down,
           "env": ename, "env_type": env.get("type"), "authorisation": auth, "target": base, "start_utc": iso(start), "end_utc": iso(end), "tool_version": ver,
           "exit_code": rc, "outcome": outcome, "command": " ".join(cmd), "output_file": "jmeter-output.txt", "notes": notes_for(a, brd, cat, tx_ids)}
    if detail: run["error_detail"] = detail
    if watch.kind == "abort": run["abort_reason"] = watch.reason
    run["monitoring"] = {"source": mon_src, "status": mon_status, "samples": mon_samples, "note": mon_note}
    json.dump(run, open(os.path.join(rd, "run.json"), "w"), indent=2)
    print(f"\nOUTCOME: {outcome} (JMeter exit {rc}" + (f"; {watch.reason or detail}" if (watch.reason or detail) else "") + f"). Window {run['start_utc']} to {run['end_utc']}. Saved in {rd}")
    runk6.build_report(d, rid, rd, a.open)
    sys.exit(0 if outcome == "passed" else 1)

if __name__ == "__main__": main()
