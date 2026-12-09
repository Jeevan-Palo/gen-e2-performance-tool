#!/usr/bin/env python3
"""Build the HTML performance execution report for one run.
Usage: python tools/report.py <project_dir> [--run RUN_ID]
Reads: brd.yaml, environments.yaml, k6/requirement-map.yaml (k6 runs) or jmeter/requirement-map.yaml (JMeter runs), runs/<run-id>/{run.json,summary.json,k6-output.txt or jmeter-output.txt}
Writes: runs/<run-id>/report.html (self-contained; open in a browser, print to PDF from there).
Every figure is read from the load tool's files; nothing is typed in by hand. Requires PyYAML.
"""
import sys, os, re, json, html, hashlib, argparse, datetime, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf, brand

esc = lambda x: html.escape(str(x if x is not None else ""))
def blank(v): return v is None or v == "" or v == [] or v == {}
def ms(v): return f"{v:,.0f} ms" if v >= 10 else f"{v:,.1f} ms"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16] if os.path.exists(p) else "missing"

def req_stats(M):
    """(count, rate_per_s, failed_rate, label). Browser-module runs emit browser_http_req_* instead of http_req*."""
    if "http_reqs" in M or "http_req_failed" in M:
        return (M.get("http_reqs") or {}).get("count"), (M.get("http_reqs") or {}).get("rate"), (M.get("http_req_failed") or {}).get("value"), "requests"
    b = M.get("browser_http_req_failed")
    if b: return int(b.get("passes", 0)) + int(b.get("fails", 0)), None, b.get("value"), "browser requests"
    return None, None, None, "requests"

def tool_name(run): return "JMeter" if run.get("engine") == "jmeter" else "k6"

def load_rmap(d, run):
    """The requirement map of the engine that produced the run, as a list of {requirement, k6_metric, threshold}."""
    if run.get("engine") == "jmeter":
        import jmetercheck
        return jmetercheck.read_map(d)[0]
    p = os.path.join(d, "k6", "requirement-map.yaml")
    return (yaml.safe_load(open(p, encoding="utf-8")) or []) if os.path.exists(p) else []

def is_generator(series): return str(series).endswith("(load generator)")

def generator_stats(mon):
    return next((v for k, v in ((mon or {}).get("summary") or {}).items() if is_generator(k)), {})

def pick_run(d, run_id, env_name):
    rd = os.path.join(d, "runs")
    if not os.path.isdir(rd): sys.exit("No runs/ folder yet. Run a test first with tools/runk6.py or tools/runjmeter.py.")
    runs = []
    for r in sorted(os.listdir(rd)):
        f = os.path.join(rd, r, "run.json")
        if os.path.exists(f): runs.append((r, json.load(open(f))))
    if run_id:
        for r, j in runs:
            if r == run_id: return r, j
        sys.exit(f"Run '{run_id}' not found.")
    loads = [x for x in runs if x[1].get("profile") == "load" and x[1].get("env") == env_name] or [x for x in runs if x[1].get("profile") == "load"] or runs
    if not loads: sys.exit("No recorded runs found.")
    return loads[-1]

THR = re.compile(r"(p\(\d+(?:\.\d+)?\)|rate|count|avg|med|max|min)(<=|<)([\d.]+)")
def parse_thr(t):
    m = THR.fullmatch(str(t).replace(" ", ""))
    return (m.group(1), m.group(2), float(m.group(3))) if m else None

def evaluate(reqs, rmap, metrics, run, peak):
    out = []
    by = {}
    for m in rmap or []:
        if isinstance(m, dict): by.setdefault(m.get("requirement"), []).append(m)
    for r in reqs:
        res = {"r": r, "status": "", "measured": "", "evidence": "", "note": ""}
        if "deferred" in str(r.get("notes", "")).lower():
            res.update(status="Deferred", note=r.get("notes", "")); out.append(res); continue
        entries = by.get(r["id"])
        if not entries: res.update(status="Not measured", note=("Resource requirements are shown in the server resources section but not judged automatically yet." if re.search(r"cpu|memory|resource", str(r.get("metric", "")), re.I) else "No metric is mapped to this requirement.")); out.append(res); continue
        vals, ok_all, evid, missing = [], True, [], False
        for e in entries:
            met = metrics.get(e.get("k6_metric")); p = parse_thr(e.get("threshold", ""))
            if met is None or p is None: missing = True; continue
            stat, op, lim = p
            v = met.get("value") if stat == "rate" else met.get(stat)
            if v is None: missing = True; continue
            ok = v < lim if op == "<" else v <= lim
            ok_all &= ok; vals.append((v, stat, lim, e["k6_metric"], ok))
            evid.append(f"{e['k6_metric']}  {e['threshold']}  measured {v:.4g}")
        if missing or not vals: res.update(status="Not measured", note="The mapped metric has no data in this run."); out.append(res); continue
        def show(v, stat): return f"{v*100:.2f}%" if stat == "rate" else ms(v)
        parts = []
        for m in vals:
            tg = re.search(r"transaction:(\w+)", m[3])
            parts.append((tg.group(1) + ": " if tg and len(vals) > 1 else "") + show(m[0], m[1]))
        shown = "; ".join(parts)
        res["evidence"] = "<br>".join(esc(x) for x in evid)
        below_peak = run.get("profile") != "load" or (peak and run.get("vus", 0) < peak)
        if below_peak and not ok_all:   # a miss at lower load is already a failure
            res.update(status="Not met", measured=shown,
                       note=f"Missed already at {run.get('vus')} user(s); the requirement applies at {peak or 'peak'} users.")
        elif below_peak:
            res.update(status="Not measured at peak load", measured=shown,
                       note=f"Indicative only: within the target at {run.get('vus')} user(s); the requirement applies at {peak or 'peak'} users.")
        else:
            res.update(status="Met" if ok_all else "Not met", measured=shown)
        out.append(res)
    return out

OUTCOMES = {"passed": ("Passed", "met"), "thresholds_failed": ("Targets missed", "notmet"),
            "aborted_by_threshold": ("Stopped early by a safety rule", "notmet"), "error": ("Did not run (load tool error)", "notmet")}
def outcome_label(o):
    """Plain-English run outcome and its pill class."""
    return OUTCOMES.get(o, (str(o or "unknown"), "nm"))

def metric_label(k, tx_names):
    m = re.fullmatch(r"transaction_duration\{transaction:(\w+)\}", k)
    if m: return f"{m.group(1)} {tx_names.get(m.group(1)) or ''}".strip() + " response time"
    m = re.fullmatch(r"http_req_duration\{api:([\w\-]+)\}", k)
    if m: return f"{m.group(1)} response time"
    return {"http_req_failed": "Failed requests", "blocked_responses": "Blocked or throttled responses (429/503)", "checks": "Checks"}.get(k, k)

def show_val(v, stat):
    if stat == "rate": return f"{v*100:.2f}%"
    if stat == "count": return f"{v:,.0f}"
    return ms(v)

def check_fails(summ):
    """[(name, fails, total)] for every k6 check that failed at least once."""
    out = {}
    def walk(g):
        cs = g.get("checks") or []
        for c in (cs.values() if isinstance(cs, dict) else cs):
            if c.get("fails"):
                n = c.get("name"); f, p = out.get(n, (0, 0)); out[n] = (f + c["fails"], p + c.get("passes", 0))
        gs = g.get("groups") or []
        for s in (gs.values() if isinstance(gs, dict) else gs): walk(s)
    walk(summ.get("root_group") or {})
    return [(n, f, f + p) for n, (f, p) in out.items()]

def slowest_api(d, M, tx):
    """(api_id, name, p95) of the slowest exported API in a transaction, or None."""
    cp = os.path.join(d, "api-catalogue.yaml")
    apis = ((yaml.safe_load(open(cp, encoding="utf-8")) or {}).get("apis") or []) if os.path.exists(cp) else []
    best = None
    for a in apis:
        v = M.get(f"http_req_duration{{api:{a.get('id')}}}") or {}
        if str(a.get("transaction")) == tx and "p(95)" in v and (best is None or v["p(95)"] > best[2]): best = (a.get("id"), a.get("name") or "", v["p(95)"])
    return best

def findings(d, M, summ, run, res, rmap, tx_names, errline=""):
    """Plain bullets saying what failed, each read from the k6 files. Empty when nothing failed."""
    out = []
    if run.get("outcome") == "error":
        out.append(f"{tool_name(run)} stopped with an error (exit code {run.get('exit_code')}) before producing results" + (f": {errline}" if errline else "") + ".")
    if run.get("outcome") == "aborted_by_threshold":
        out.append(f"A safety rule stopped the run early at {run.get('vus')} user(s), so it did not complete its planned duration" + (f" ({run['abort_reason']})" if run.get("abort_reason") else "") + ".")
    reqs_by = {}
    for e in rmap or []:
        if isinstance(e, dict): reqs_by.setdefault((e.get("k6_metric"), str(e.get("threshold", "")).replace(" ", "")), []).append(e.get("requirement"))
    seen = set()
    for k, v in sorted(M.items()):
        bad = [t for t, x in (v.get("thresholds") or {}).items() if x]
        if not bad: continue
        parsed = [(t, parse_thr(t)) for t in bad]
        known = [(t, p) for t, p in parsed if p]
        if not known: out.append(f"{metric_label(k, tx_names)}: threshold(s) {', '.join(bad)} crossed."); continue
        stat = known[0][1][0]; val = v.get("value") if stat == "rate" else v.get(stat)
        if val is None: continue
        lims = []
        for t, (st, op, lim) in sorted(known, key=lambda x: x[1][2]):
            ids = reqs_by.get((k, t.replace(" ", "")), []); seen.update(ids)
            lims.append(f"{op} {show_val(lim, st)}" + (f" ({', '.join(ids)})" if ids else ""))
        lim0 = min(p[2] for _, p in known)
        over = f", {(val / lim0 - 1) * 100:.0f}% over the target" if lim0 and stat not in ("rate", "count") else ""
        sl = re.sub(r"p\((\d+)\)", r"p\1", stat)
        line = f"{metric_label(k, tx_names)} ({sl}): measured {show_val(val, stat)}; limit{'s' if len(lims) > 1 else ''} crossed: {', '.join(lims)}{over}."
        m = re.fullmatch(r"transaction_duration\{transaction:(\w+)\}", k)
        sa = slowest_api(d, M, m.group(1)) if m else None
        if sa: line += f" Slowest call in it: {sa[0]} {sa[1]} (p95 {ms(sa[2])})."
        out.append(line)
    for x in res:
        if x["status"] == "Not met" and x["r"]["id"] not in seen:
            out.append(f"{x['r']['id']} ({x['r'].get('transaction')}, {x['r'].get('metric')} {x['r'].get('target')}): measured {x['measured']}.")
    for n, f, t in check_fails(summ):
        out.append(f"Check '{n}' failed {f:,} of {t:,} times ({f / t * 100:.1f}%).")
    return out


PAL = brand.PAL
def line_chart(samples, key, unit, names, tmax, band):
    W, L, R, T, B = 760, 56, 12, 10, 28
    H = 190
    vals = [s[key] for s in samples if s.get(key) is not None]
    if not vals: return ""
    top = max(vals) * 1.15 or 1
    x = lambda t: L + (W - L - R) * t / (tmax or 1); y = lambda v: T + (H - T - B) * (1 - v / top)
    s = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="{esc(unit)} over time">']
    if band: s.append(f'<rect x="{x(band[0]):.1f}" y="{T}" width="{max(x(band[1])-x(band[0]),1):.1f}" height="{H-T-B}" fill="#008F68" opacity="0.07"/>')
    for g in (0, 0.5, 1):
        s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(top*g):.1f}" y2="{y(top*g):.1f}" stroke="#d6e6df"/><text x="{L-6}" y="{y(top*g)+4:.1f}" text-anchor="end" class="ax">{top*g:.0f}</text>')
    s.append(f'<text x="{L}" y="{H-8}" class="ax">0 s</text><text x="{W-R}" y="{H-8}" text-anchor="end" class="ax">{tmax:.0f} s</text><text x="{L}" y="{T+2}" class="ax" dy="-1">{esc(unit)}</text>')
    for i, n in enumerate(names):
        pts = [(x(p["t_s"]), y(p[key])) for p in samples if p["series"] == n and p.get(key) is not None]
        if pts: s.append(f'<polyline fill="none" stroke="{PAL[i % len(PAL)]}" stroke-width="2" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>')
    s.append("</svg>")
    s.append("<p class='muted legend'>" + "".join(f'<span class="sw" style="background:{PAL[i % len(PAL)]}"></span>{esc(n)} ' for i, n in enumerate(names)) + ("&nbsp; Shaded: steady-state phase." if band else "") + "</p>")
    return "".join(s)

def monitoring_html(mon, run, env):
    m = env.get("monitoring") or {}
    if mon and mon.get("samples"):
        names = sorted({p["series"] for p in mon["samples"]}, key=lambda n: (is_generator(n), n))
        sm = mon.get("summary") or {}
        how = "sampled about every {} s while the test ran" if mon.get("source") == "docker_stats" else "queried after the run for the run's UTC window at {} s resolution"
        h = [f"<p>Source: <b>{esc(mon.get('source'))}</b>{' (' + esc(mon.get('resources')) + ')' if mon.get('resources') else ''}, {how.format(esc(mon.get('interval_seconds')))}. {esc(mon.get('cpu_note') or 'CPU % follows Docker: 100% = one full core')}. Averages and p95 cover the steady phase of the load profile; the maximum covers the whole run.</p>"]
        if mon.get("errors"): h.append(f"<p class='muted'>Collection warnings: {esc('; '.join(mon['errors']))}</p>")
        h.append("<table><tr><th>Component</th><th class='n'>CPU avg</th><th class='n'>CPU p95</th><th class='n'>CPU max</th><th class='n'>Memory avg</th><th class='n'>Memory max</th><th class='n'>Samples</th></tr>")
        f = lambda v, u: f"{v:,.1f} {u}" if v is not None else "&ndash;"
        mem = lambda r, k: f(r.get(f"mem_{k}_mib"), "MiB") if r.get(f"mem_{k}_mib") is not None or mon.get("source") == "docker_stats" else f(r.get(f"mem_{k}_pct"), "%")
        for n in names:
            r = sm.get(n) or {}
            h.append(f"<tr><td>{esc(n)}</td><td class='n'>{f(r.get('cpu_avg'), '%')}</td><td class='n'>{f(r.get('cpu_p95'), '%')}</td><td class='n'>{f(r.get('cpu_max_run'), '%')}</td><td class='n'>{mem(r, 'avg')}</td><td class='n'>{mem(r, 'max')}</td><td class='n'>{esc(r.get('samples'))}</td></tr>")
        h.append("</table>")
        tmax, band = mon.get("duration_s") or max(p["t_s"] for p in mon["samples"]), mon.get("steady_window_s")
        h.append("<h3>CPU over time</h3>" + line_chart(mon["samples"], "cpu_pct", "CPU %", names, tmax, band))
        mib = [n for n in names if any(p.get("mem_mib") is not None for p in mon["samples"] if p["series"] == n)]
        if mib: h.append("<h3>Memory over time</h3>" + line_chart(mon["samples"], "mem_mib", "Memory MiB", mib, tmax, band))
        pct = [n for n in names if mon.get("source") != "docker_stats" and not any(p.get("mem_mib") is not None for p in mon["samples"] if p["series"] == n) and any(p.get("mem_pct") is not None for p in mon["samples"] if p["series"] == n)]
        if pct: h.append("<h3>Memory % over time</h3>" + line_chart(mon["samples"], "mem_pct", "Memory %", pct, tmax, band))
        if any(is_generator(n) for n in names): h.append(f"<p class='muted'>The load generator ({esc(next((n for n in names if is_generator(n)), 'load tool').split(' (')[0])}) is shown so you can tell whether it, and not the application, was the bottleneck.</p>")
        return "".join(h)
    st = (run.get("monitoring") or {})
    if st.get("status") == "unavailable": return f"<p class='muted'>Configured source <b>{esc(st.get('source'))}</b> could not be collected: {esc(st.get('note'))}</p>"
    if st.get("status") == "not_built": return f"<p class='muted'>{esc(st.get('note'))}. No server-side data was collected.</p>"
    return f"<p class='muted'>Not collected in this run (monitoring source: {esc(m.get('source') or 'none')}). {esc(m.get('detail'))}</p>"

def api_table(d, M):
    """Per-API response times from the k6 sub-metrics http_req_duration{api:ID} (the script must name them in thresholds, or k6 does not export them)."""
    cp = os.path.join(d, "api-catalogue.yaml")
    apis = {a.get("id"): a for a in ((yaml.safe_load(open(cp, encoding="utf-8")) or {}).get("apis") or [])} if os.path.exists(cp) else {}
    found = {}
    for k, v in M.items():
        m = re.fullmatch(r"http_req_duration\{api:([\w\-]+)\}", k)
        if m: found[m.group(1)] = v
    if not found: return "<h3>Response times per API</h3><p class='muted'>Per-API timings were not exported in this run.</p>"
    rows = []
    for i in sorted(found):
        v, a = found[i], apis.get(i, {}); n = (M.get(f"http_reqs{{api:{i}}}") or {}).get("count")
        rows.append(f"<tr><td>{esc(i)}</td><td>{esc(a.get('name', ''))}<br><span class='muted'>{esc(a.get('method', ''))} {esc(a.get('path', ''))}</span></td><td>{esc(a.get('transaction', ''))}</td><td class='n'>{f'{int(n):,}' if n is not None else '&ndash;'}</td>"
                    + "".join(f"<td class='n'>{esc(ms(v[k])) if k in v else '&ndash;'}</td>" for k in ("avg", "med", "p(90)", "p(95)", "p(99)", "max")) + "</tr>")
    return ("<h3>Response times per API</h3><table><tr><th>API</th><th>Call</th><th>Transaction</th><th class='n'>Requests</th><th class='n'>Average</th><th class='n'>Median</th><th class='n'>p90</th><th class='n'>p95</th><th class='n'>p99</th><th class='n'>Max</th></tr>"
            + "".join(rows) + "</table><p class='muted'>One request per call, measured by the load tool (client side). Shown for diagnosis; the targets above apply to transactions.</p>")

def bar_chart(rows):
    """Bars show how much of each target is used (100% line = the target). Rows without a target are listed in the table only."""
    items = []
    for r in rows:
        for k in ("95", "99"):
            t = r.get("t" + k)
            if t: items.append((f"{r['label']} p{k}", r["p" + k], t))
    if not items: return "<p class='muted'>No targets are mapped to transaction timings, so the table below lists the measured values.</p>"
    W, L, R, H = 760, 80, 230, 30
    h = H * len(items) + 40
    scale = lambda v: (W - L - R) * min(v, 1.5) / 1.5
    s = [f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="Share of each response-time target used" class="chart">']
    s.append(f'<line x1="{L+scale(1):.1f}" x2="{L+scale(1):.1f}" y1="4" y2="{h-26}" class="tgt"><title>100% = the target</title></line>')
    s.append(f'<text x="{L+scale(1):.1f}" y="{h-10}" text-anchor="middle" class="ax">target (100%)</text><text x="{L}" y="{h-10}" class="ax">0%</text>')
    for i, (lab, v, t) in enumerate(items):
        y = 8 + i * H; frac = v / t; bad = frac > 1
        s.append(f'<text x="{L-10}" y="{y+13}" text-anchor="end" class="lbl">{esc(lab)}</text>')
        s.append(f'<rect x="{L}" y="{y}" width="{max(scale(frac),2):.1f}" height="18" rx="3" class="{"bbad" if bad else "b95"}"/>')
        s.append(f'<text x="{L+max(scale(frac),2)+8:.1f}" y="{y+13}" class="val">{esc(ms(v))} of {esc(ms(t))} ({frac*100:.0f}%)</text>')
    s.append("</svg>")
    s.append("<p class='muted legend'>Each bar shows the measured value as a share of its target. A bar that reaches the dashed line has used the whole target.</p>")
    return "".join(s)

ROWCLS = {"Not met": " class='rbad'", "Not measured at peak load": " class='rwarn'", "Met": " class='rok'"}
def tcell(v, k, r):
    """Table cell for one timing stat; p95/p99 over their mapped target are flagged in text and colour."""
    if k not in v: return "<td class='n'>&ndash;</td>"
    t = r.get("t" + k[2:4]) if k in ("p(95)", "p(99)") else None
    if t and v[k] > t: return f"<td class='n'><span class='over' title='Target {esc(ms(t))}'>{esc(ms(v[k]))} &#9650;</span></td>"
    return f"<td class='n'>{esc(ms(v[k]))}</td>"

def readiness_qualifiers(F):
    """Conditions that make a passing test result different from a general readiness claim."""
    run, brd = F["run"], F["brd"]
    out = []
    if re.search(r"localhost|127\.0\.0\.1", str(run.get("target", ""))):
        out.append("the application and load generator shared a local machine")
    if str((brd.get("workload") or {}).get("basis", "")).lower() == "assumed":
        out.append("the load model and targets are assumptions")
    if str((brd.get("meta") or {}).get("status", "")).lower() == "draft":
        out.append("the BRD is still Draft")
    return out

def recommendations(d, F, hist=(), peak=None, superseded=()):
    """Deterministic follow-up items based on observed results and explicitly stated BRD scope."""
    M, run, res, brd, mon = F["M"], F["run"], F["res"], F["brd"], F["mon"]
    vus = run.get("vus")
    out = []
    for row in F["rows"]:
        for k in ("95", "99"):
            t, v = row.get("t" + k), row.get("p" + k)
            if t and v > t:
                sa = slowest_api(d, M, row["id"])
                out.append(f"Speed up {row['id']} {F['tx_names'].get(row['id']) or ''}: its p{k} is {ms(v)} against a target of {ms(t)} at {vus} user(s) ({(v / t - 1) * 100:.0f}% over). "
                           + (f"Start with {sa[0]} {sa[1]}, its slowest call (p95 {ms(sa[2])}), then profile the other calls in this transaction. " if sa else "")
                           + "Re-run the same load step afterwards to confirm the gain.")
                break
    fail = req_stats(M)[2] or 0
    if fail > 0:
        with open(os.path.join(F["rdir"], "summary.json"), encoding="utf-8") as f:
            cf = check_fails(json.load(f))
        out.append(f"Find out why {fail*100:.2f}% of requests failed at {vus} user(s)" + (f" (check '{cf[0][0]}' failed {cf[0][1]:,} times)" if cf else "")
                   + f": review the application and server logs for {run.get('start_utc')} to {run.get('end_utc')} UTC.")
    if int((M.get("blocked_responses") or {}).get("count") or 0):
        out.append("Requests were blocked or throttled (429/503): agree a rate-limit exemption or a dedicated test environment with the environment owner before the next run.")
    if run.get("outcome") == "aborted_by_threshold":
        out.append(f"The run at {vus} user(s) was stopped by a safety rule; fix the points above before stepping the load up again.")
    top = max([j.get("vus", 0) for _, j, _, _ in hist if j.get("profile") == "load"] or [run.get("vus", 0)])
    if peak and top < peak:
        out.append(f"Re-test at the agreed peak of {peak} users once the points above are addressed; the highest load tested so far is {top} user(s).")
    if not (mon and mon.get("samples")):
        out.append("Collect server CPU and memory during the next run (monitoring in environments.yaml), so slow responses can be linked to server load.")
    else:
        k6s = generator_stats(mon)
        if (k6s.get("cpu_max_run") or 0) >= 100:
            out.append(f"The load generator peaked at {k6s['cpu_max_run']:.0f}% CPU; run {tool_name(run)} on a machine with spare cores so it does not distort the timings.")
        for name, stats in sorted((mon.get("summary") or {}).items()):
            if is_generator(name):
                continue
            cpu95, cpu_max = stats.get("cpu_p95"), stats.get("cpu_max_run")
            if (isinstance(cpu95, (int, float)) and cpu95 >= 80) or (isinstance(cpu_max, (int, float)) and cpu_max >= 100):
                values = []
                if isinstance(cpu95, (int, float)): values.append(f"p95 {cpu95:.1f}%")
                if isinstance(cpu_max, (int, float)): values.append(f"maximum {cpu_max:.1f}%")
                out.append(f"Review CPU headroom on {name}: {' and '.join(values)}; treat these sampled values as indicators, not agreed acceptance targets.")
    if re.search(r"localhost|127\.0\.0\.1", str(run.get("target", ""))):
        out.append("Run the load tool on a separate machine from the application, so they do not compete for CPU.")
    if str((brd.get("workload") or {}).get("basis", "")).lower() == "assumed":
        out.append("Confirm the load model and targets with the business owner; they are currently assumptions of the test lead.")
    nop = [x["r"]["id"] for x in res if not str(x["r"].get("priority") or "").strip()]
    if nop: out.append(f"Set a priority (Must, Should or Could) for {', '.join(nop)} in the BRD, so the importance of each result is clear.")
    dfr = [x["r"]["id"] for x in res if x["status"] == "Deferred"]
    if dfr: out.append(f"Plan a later test phase for the deferred requirement(s) {', '.join(dfr)}.")
    oi = [o for o in (brd.get("open_items") or []) if str(o.get("status", "")).lower() == "open" and o.get("question")]
    if oi: out.append(f"Close the {len(oi)} open item(s) listed below before the results are signed off.")
    if run.get("profile") == "load":
        maxima = []
        for row in F["rows"]:
            target = row.get("t95")
            stats = M.get(f"transaction_duration{{transaction:{row['id']}}}") or {}
            maximum = stats.get("max")
            if target and isinstance(maximum, (int, float)) and maximum > target:
                maxima.append((maximum, row, target))
        if maxima:
            maximum, row, target = max(maxima, key=lambda x: x[0])
            out.append(f"Review the slowest observed transaction maximum: {row['id']} {F['tx_names'].get(row['id']) or ''} reached {ms(maximum)}; the defined target is p95 < {ms(target)}, so this maximum is not itself a p95 target failure. Agree a separate tail-latency target if these outliers matter.")
        not_in_scope = [str(x.get("type")) for x in (brd.get("test_types") or [])
                        if str(x.get("type", "")).lower() in ("stress", "spike", "endurance (soak)")
                        and str(x.get("needed", "")).lower() in ("no", "false")]
        if not_in_scope:
            out.append(f"No capacity-above-peak or sustained-load result is provided; the BRD marks {', '.join(not_in_scope)} as not needed. Agree approved scope and limits if those questions need answers.")
    if superseded:
        earlier_failures = []
        for _, old_run, old_metrics, _ in superseded:
            old_fail = req_stats(old_metrics)[2] or 0
            if old_fail > 0:
                earlier_failures.append(f"{old_run.get('vus')} user(s): {old_fail*100:.2f}%")
        if earlier_failures:
            out.append(f"Earlier runs marked Superseded recorded failed requests ({'; '.join(earlier_failures)}). They are excluded from the selected-series trend; document their investigation and disposition before sign-off.")
    if F["vcls"] == "ok": out.insert(0, f"Keep this run as a performance baseline at {vus} users for future comparisons.")
    return out

CSS = brand.CSS

def build(d, run_id=None):
    """Compute everything for one run. Returns (report_html, facts). Writes nothing."""
    d = d.rstrip("/")
    brd = yaml.safe_load(open(os.path.join(d, "brd.yaml"), encoding="utf-8")) or {}
    cfg = envconf.load(d) or {}
    rid, run = pick_run(d, run_id, cfg.get("active"))
    rdir = os.path.join(d, "runs", rid)
    summ = json.load(open(os.path.join(rdir, "summary.json"))); M = summ["metrics"]
    env = (cfg.get("environments") or {}).get(run.get("env")) or {}
    rmap = load_rmap(d, run); tool = tool_name(run)
    meta, wl = brd.get("meta") or {}, brd.get("workload") or {}
    pm = re.search(r"\d[\d,]*", str(wl.get("peak_concurrent_users", ""))); peak = int(pm.group(0).replace(",", "")) if pm else 0
    reqs = [r for r in (brd.get("requirements") or []) if r.get("id") and r.get("metric")]
    res = evaluate(reqs, rmap, M, run, peak)
    cnt = lambda s: sum(1 for x in res if x["status"] == s)
    musts = [x for x in res if str(x["r"].get("priority", "")).lower() == "must" and x["status"] != "Deferred"]
    passed_run = run.get("outcome") == "passed"
    errline = run.get("error_detail") or ""
    if run.get("outcome") == "error" and not errline:
        try:
            for ln in open(os.path.join(rdir, "k6-output.txt"), encoding="utf-8", errors="replace"):
                m = re.search(r'level=error msg="(.*?)"( hint|$)', ln.strip())
                if m: errline = m.group(1).replace("\\n", " ").replace("\\t", " ")[:220]; break
        except OSError: pass
    if run.get("outcome") == "error":
        vcls, vtxt, vsub = "bad", "FAIL: the run failed before it produced results", f"{tool} stopped with an error (exit code {run.get('exit_code')}), so no requirement could be judged. " + (f"First error: {errline}. " if errline else "") + f"Typical causes: the target was not reachable, or the script could not start. See {run.get('output_file', 'k6-output.txt')} in the run folder."
    elif cnt("Not met"): vcls, vtxt, vsub = "bad", f"FAIL: {cnt('Not met')} requirement(s) not met", f"At {run.get('vus')} user(s)" + (f", below the agreed peak of {peak} users" if peak and run.get("vus", 0) < peak else "") + f". Run outcome: {outcome_label(run.get('outcome'))[0]}."
    elif not passed_run: vcls, vtxt, vsub = "bad", f"FAIL: {outcome_label(run.get('outcome'))[0]}", f"At {run.get('vus')} user(s). A safety rule stopped the run or a {tool} threshold was crossed; see what failed below."
    elif cnt("Not measured at peak load"): vcls, vtxt, vsub = "warn", f"INCONCLUSIVE: the run passed every {tool} threshold at {run.get('vus')} user(s), but the requirements apply at {peak} users", f"{cnt('Not measured at peak load')} requirement(s) cannot be judged yet. Their figures are shown as indicative only."
    else: vcls, vtxt, vsub = "ok", "PASS: all active requirements were met", f"At {run.get('vus')} concurrent users."
    if cnt("Deferred") and vcls != "bad" or (cnt("Deferred") and run.get("outcome") == "passed"):
        dm = sum(1 for x in res if x["status"] == "Deferred" and str(x["r"].get("priority", "")).lower() == "must")
        vsub += f" {cnt('Deferred')} requirement(s) ({dm} Must) are deferred to a later phase and were not tested."
    # rows for chart / table
    tx_names = {t.get("id"): t.get("name") for t in (brd.get("transactions") or [])}
    share = {t.get("id"): t.get("traffic_share") for t in (brd.get("transactions") or [])}
    targets = {}
    for e in rmap or []:
        m = re.search(r"transaction:(\w+)", str(e.get("k6_metric", ""))); p = parse_thr(e.get("threshold", ""))
        if m and p and p[0].startswith("p("): targets.setdefault(m.group(1), {})["t" + re.search(r"\d+", p[0]).group(0)] = p[2]
    rows = []
    for k, v in M.items():
        m = re.fullmatch(r"transaction_duration\{transaction:(\w+)\}", k)
        if m and "p(95)" in v: rows.append({"id": m.group(1), "label": m.group(1), "p95": v["p(95)"], "p99": v.get("p(99)", v["p(95)"]), **targets.get(m.group(1), {})})
    rows.sort(key=lambda r: r["id"])
    g = lambda k, f="value": (M.get(k) or {}).get(f)
    rq_n, rq_rate, rq_fail, rq_lbl = req_stats(M)
    dash = os.path.exists(os.path.join(rdir, "dashboard.html"))
    mp = os.path.join(rdir, "monitoring.json"); mon = json.load(open(mp)) if os.path.exists(mp) else None
    P = []
    P.append(brand.doc_start(f"Performance test execution report - {meta.get('application')} - {rid}", "Performance test execution report", f"{esc(meta.get('application'))} &middot; {esc(meta.get('client'))}"))
    P.append("<div class='meta'>" + "".join(f"<div><b>{esc(k)}</b>{esc(v)}</div>" for k, v in [
        ("Run", rid), ("Test window (UTC)", f"{run.get('start_utc')} to {run.get('end_utc')}"), ("Load", f"{run.get('vus')} user(s), {run.get('profile')}"),
        ("Profile", f"ramp-up {run.get('ramp_up')}, steady {run.get('steady')}, ramp-down {run.get('ramp_down')}" if run.get("profile") == "load" else "1 user, 1 pass"),
        ("Environment", f"{run.get('env')} ({run.get('env_type')})"), ("Target", run.get("target")), ("BRD", f"v{meta.get('version')} ({meta.get('status')})"), ("Tool", (run.get("tool_version") or run.get("k6_version") or "").split(" (")[0])]) + "</div>")
    qualifiers = readiness_qualifiers({"run": run, "brd": brd})
    if vcls == "ok" and qualifiers:
        vtxt = "PASS under test conditions: all active requirements met"
        vsub += " This is not production-readiness confirmation; " + "; ".join(qualifiers) + "."
    P.append(f"<div class='banner {vcls}'><b>{esc(vtxt)}</b><small>{esc(vsub)}</small></div>")
    fnd = findings(d, M, summ, run, res, rmap, tx_names, errline)
    if fnd: P.append("<section class='findings' aria-labelledby='wf'><h3 id='wf'>What failed and why</h3><ul>" + "".join(f"<li>{esc(x)}</li>" for x in fnd) + f"</ul><p class='muted'>Each point is read from the {tool} output of this run.</p></section>")
    P.append(f"<h2>1. Requirement results</h2><p class='muted'>Must requirements: {sum(1 for x in musts if x['status']=='Met')} met, {sum(1 for x in musts if x['status']=='Not met')} not met, {sum(1 for x in musts if x['status']=='Not measured at peak load' or x['status']=='Not measured')} not measured. Deferred requirements are outside this phase.</p>")
    cls = {"Met": "met", "Not met": "notmet", "Not measured at peak load": "nm", "Not measured": "nm", "Deferred": "def"}
    P.append("<table><tr><th>ID</th><th>Transaction</th><th>Requirement</th><th>Load condition</th><th>Priority</th><th>Result</th><th>Measured</th></tr>")
    for x in res:
        r = x["r"]
        P.append(f"<tr{ROWCLS.get(x['status'], '')}><td>{esc(r['id'])}</td><td>{esc(r.get('transaction'))}</td><td>{esc(r.get('metric'))} {esc(r.get('target'))}" + (f" at {esc(r.get('percentile'))}" if r.get("percentile") not in (None, "", "n/a") else "") + f"</td><td>{esc(r.get('load_condition'))}</td><td>{esc(r.get('priority'))}</td><td><span class='pill {cls.get(x['status'],'nm')}'>{esc(x['status'])}</span></td><td>{esc(x['measured']) or '&ndash;'}" + (f"<br><span class='muted'>{esc(x['note'])}</span>" if x["note"] else "") + "</td></tr>")
    P.append("</table>")
    P.append("<details><summary>Evidence behind each result</summary><table><tr><th>ID</th><th>Metric, threshold and measured value</th></tr>" + "".join(f"<tr><td>{esc(x['r']['id'])}</td><td><code>{x['evidence'] or 'no data'}</code></td></tr>" for x in res if x["status"] != "Deferred") + "</table></details>")
    P.append("<h2>2. Response times per transaction</h2>" + bar_chart(rows))
    P.append("<table><tr><th>Transaction</th><th class='n'>Traffic share</th><th class='n'>Average</th><th class='n'>Median</th><th class='n'>p90</th><th class='n'>p95</th><th class='n'>p99</th><th class='n'>Max</th></tr>")
    for r in rows:
        v = M[f"transaction_duration{{transaction:{r['id']}}}"]
        P.append(f"<tr><td>{esc(r['id'])} {esc(tx_names.get(r['id'],''))}</td><td class='n'>{esc(share.get(r['id'],'&ndash;'))}</td>" + "".join(tcell(v, k, r) for k in ("avg", "med", "p(90)", "p(95)", "p(99)", "max")) + "</tr>")
    P.append("</table><p class='muted'>A transaction is timed from its first request to the last response, as defined in the BRD. All timings are measured by the load tool (client side). Values over their target are marked <span class='over'>over target</span>.</p>")
    P.append(api_table(d, M))
    P.append("<h2>3. Load and stability</h2><div class='kpis'>" + "".join(f"<div><b>{esc(b)}</b><span>{esc(s)}</span></div>" for b, s in [
        (f"{rq_n:,}" if rq_n is not None else "n/a", f"{rq_lbl} sent"),
        (f"{rq_rate:.1f}/s" if rq_rate is not None else "n/a", "average request rate"),
        (f"{(rq_fail or 0)*100:.2f}%", f"{rq_lbl} failed"),
        (f"{int(g('blocked_responses','count') or 0)}", "blocked or throttled (429/503)"),
        (f"{int(g('iterations','count') or 0):,}", "user journeys completed"),
        (f"{int(g('vus_max') or 0)}", "peak virtual users"),
        (f"{(g('checks') or 0)*100:.1f}%", "checks passed")]) + "</div>")
    mix = ", ".join(f"{k} {v}" for k, v in share.items() if v)
    P.append(f"<p>Traffic mix: {esc(mix) or 'n/a'}. Think time: {esc(wl.get('think_time'))}.</p>")
    P.append("<h2>4. Server resources (CPU and memory)</h2>" + monitoring_html(mon, run, env))
    lim = []
    if run.get("profile") != "load" or (peak and run.get("vus", 0) < peak): lim.append(f"This run used {run.get('vus')} user(s). The requirements apply at {peak or 'peak'} users, so results within target are reported as not measured at peak load; a target already missed at this lower load is reported as not met.")
    if re.search(r"localhost|127\.0\.0\.1", str(run.get("target", ""))): lim.append("The load tool and the application ran on the same machine, so they competed for CPU and the timings are not representative of a separate production setup.")
    if not (mon and mon.get("samples")): lim.append("No server-side CPU or memory data was collected.")
    else:
        lim.append("CPU and memory come from Docker's own statistics (sampled every few seconds); treat them as indicative, not exact host usage.")
        k6s = generator_stats(mon)
        if (k6s.get("cpu_max_run") or 0) >= 100: lim.append(f"The load generator ({tool}) peaked at {k6s['cpu_max_run']:.0f}% CPU (more than one full core); check that the machine had spare cores, or the timings may be affected.")
    lim += [str(x) for x in run.get("notes") or []]
    if str(wl.get("basis", "")).lower() == "assumed": lim.append("The load model and the targets are assumptions of the test lead, not figures agreed with a business owner.")
    if env.get("verified", {}).get("note"): lim.append("Environment check: " + str(env["verified"]["note"]) + ".")
    P.append("<h2>5. Limitations of this report</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in lim) + "</ul>")
    facts = {"brd": brd, "meta": meta, "run": run, "rid": rid, "rdir": rdir, "res": res, "vcls": vcls, "vtxt": vtxt, "vsub": vsub, "peak": peak,
             "lim": lim, "rows": rows, "share": share, "tx_names": tx_names, "env": env, "M": M, "mon": mon, "dash": dash, "findings": fnd, "rmap": rmap}
    section = 6
    so = brd.get("scope_out") or []
    if so:
        P.append(f"<h2>{section}. Out of scope in this phase</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in so) + "</ul>")
        section += 1
    oi = [o for o in (brd.get("open_items") or []) if str(o.get("status", "")).lower() == "open" and o.get("question")]
    if oi:
        P.append(f"<h2>{section}. Open items</h2><ul>" + "".join(f"<li>{esc(o['question'])}</li>" for o in oi) + "</ul>")
        section += 1
    ab = brd.get("abort_conditions") or []
    P.append(f"<h2>{section}. Safety rules and outcome</h2><p>Run outcome: <span class='pill " + outcome_label(run.get("outcome"))[1] + "'>" + esc(outcome_label(run.get("outcome"))[0]) + f"</span> ({tool} code <code>" + esc(run.get("outcome")) + "</code>, exit code " + esc(run.get("exit_code")) + "). Authorisation to test this environment: <b>" + esc(run.get("authorisation")) + "</b>.</p>" + ("<table><tr><th>Stop condition</th><th>Threshold</th><th>Action</th></tr>" + "".join(f"<tr><td>{esc(x.get('condition'))}</td><td>{esc(x.get('threshold'))}</td><td>{esc(x.get('action'))}</td></tr>" for x in ab) + "</table>" if ab else ""))
    section += 1
    P.append(f"<h2>{section}. Evidence files</h2><table><tr><th>File</th><th>SHA-256 (first 16)</th></tr>" + "".join(f"<tr><td><code>runs/{esc(rid)}/{f}</code></td><td><code>{sha(os.path.join(rdir, f))}</code></td></tr>" for f in ("run.json", "summary.json", run.get("output_file", "k6-output.txt")) + (("results.jtl",) if os.path.exists(os.path.join(rdir, "results.jtl")) else ())) + "</table>" + (f"<p>Detailed k6 charts: <a href='dashboard.html'>dashboard.html</a> (open from the same folder).</p>" if dash else "") + f"<details><summary>Command used</summary><p><code>{esc(run.get('command'))}</code></p></details>")
    section += 1
    recs = recommendations(d, facts, peak=peak)
    P.append(f"<h2>{section}. Recommendations</h2>" + ("<ol>" + "".join(f"<li>{esc(x)}</li>" for x in recs) + "</ol>" if recs else "<p>No additional actions were triggered by the measured results.</p>") +
             "<p class='muted'>Generated by fixed rules from the measured results and BRD scope; recommendations are not additional acceptance criteria.</p>")
    P.append(f"<footer>Generated {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC by tools/report.py. Figures are read directly from the {tool} output files; nothing is edited by hand. Prepared by: {esc(meta.get('prepared_by')) or 'not stated'}.</footer>" + brand.doc_end())
    return "\n".join(P), facts

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--run"); a = ap.parse_args()
    page, f = build(a.project, a.run)
    out = os.path.join(f["rdir"], "report.html"); open(out, "w", encoding="utf-8").write(page); print("Wrote", out)

if __name__ == "__main__": main()
