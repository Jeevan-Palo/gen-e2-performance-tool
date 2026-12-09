#!/usr/bin/env python3
"""Server-side monitoring during a run.
Sources (set per environment in environments.yaml, monitoring.source):
  docker_stats  samples CPU and memory of the listed Docker containers while the run is in progress (and of the load tool itself, k6 or JMeter)
  azure         Azure Monitor metrics through the az CLI (uses the existing `az login`), queried for the run's UTC window after the run
  aws           CloudWatch metrics through the aws CLI (uses an AWS CLI profile or SSO), queried for the run's UTC window after the run
  dynatrace     Dynatrace Metrics API v2; the API token is read from the env var named in monitoring.token_env_var
  client_apm    not built yet: runk6/runjmeter say so and collect nothing
For the cloud sources the load tool itself is still sampled locally, and the run waits up to monitoring.settle_seconds for late metrics.
Usage: python tools/monitor.py check <project_dir>     preflight: one sample (docker_stats) or a query of the last 15 minutes (cloud sources)
CPU % for Docker and the load generator: 100% = one full core (can exceed 100 on several cores). Cloud CPU %: percent of the resource's capacity
as the provider reports it, except Azure NanoCores/MilliCores metrics, which are converted to the Docker convention.
"""
import sys, os, re, json, time, shutil, subprocess, threading, datetime, statistics, urllib.request, urllib.parse, urllib.error

UNITS = {"b": 1, "kb": 1e3, "kib": 1024, "mb": 1e6, "mib": 1024**2, "gb": 1e9, "gib": 1024**3, "tb": 1e12, "tib": 1024**4}
FMT = "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}"
iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def parse_bytes(s):
    m = re.fullmatch(r"\s*([\d.]+)\s*([A-Za-z]+)\s*", s or "")
    return float(m.group(1)) * UNITS.get(m.group(2).lower(), 1) if m else None

def parse_line(line):
    """'name|12.34%|45.2MiB / 7.6GiB|0.58%' -> dict, or None"""
    p = line.strip().split("|")
    if len(p) != 4: return None
    try:
        used = parse_bytes(p[2].split("/")[0])
        return {"series": p[0], "cpu_pct": float(p[1].strip().rstrip("%")), "mem_mib": round(used / 1024**2, 2) if used is not None else None,
                "mem_pct": float(p[3].strip().rstrip("%") or 0)}
    except ValueError:
        return None

def docker_sample(containers, timeout=40):
    """One sample of all listed containers. Returns (rows, error_text_or_None)."""
    if not containers: return [], None
    try:
        r = subprocess.run(["docker", "stats", "--no-stream", "--format", FMT, *containers], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError: return [], "docker command not found"
    except subprocess.TimeoutExpired: return [], "docker stats timed out"
    rows = [x for x in (parse_line(l) for l in r.stdout.splitlines()) if x]
    err = None
    if r.returncode != 0 or len(rows) < len(containers):
        found = {x["series"] for x in rows}
        missing = [c for c in containers if c not in found]
        err = ((r.stderr or "").strip().splitlines() or ["docker stats failed"])[0][:200] if r.returncode != 0 else f"no data for: {', '.join(missing)}"
    return rows, err

def docker_ready(containers):
    rows, err = docker_sample(containers)
    return (len(rows) > 0 and err is None), (err or "")

def cpu_seconds(pid):
    """Cumulative CPU seconds of a process, or None."""
    try:
        st = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        return (int(st[11]) + int(st[12])) / os.sysconf("SC_CLK_TCK")
    except Exception: pass
    try:
        t = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()
        parts = [float(x) for x in t.split(":")]
        sec = 0.0
        for x in parts: sec = sec * 60 + x
        return sec
    except Exception: return None

def rss_mib(pid):
    try:
        for l in open(f"/proc/{pid}/status"):
            if l.startswith("VmRSS:"): return round(int(l.split()[1]) / 1024, 2)
    except Exception: pass
    try:
        kb = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()
        return round(int(kb) / 1024, 2)
    except Exception: return None

def pct95(v):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))] if v else None

def summarise(samples, window):
    out = {}
    for name in sorted({s["series"] for s in samples}):
        a = [s for s in samples if s["series"] == name]
        st = [s for s in a if window is None or window[0] <= s["t_s"] <= window[1]] or a
        cpu = [s["cpu_pct"] for s in st if s.get("cpu_pct") is not None]; mem = [s["mem_mib"] for s in st if s.get("mem_mib") is not None]
        mp = [s["mem_pct"] for s in st if s.get("mem_pct") is not None]; mpa = [s["mem_pct"] for s in a if s.get("mem_pct") is not None]
        out[name] = {"samples": len(a), "steady_samples": len(st),
                     "cpu_avg": round(statistics.mean(cpu), 1) if cpu else None, "cpu_p95": round(pct95(cpu), 1) if cpu else None,
                     "cpu_max_run": round(max([s["cpu_pct"] for s in a if s.get("cpu_pct") is not None] or [0]), 1) if a else None,
                     "mem_avg_mib": round(statistics.mean(mem), 1) if mem else None,
                     "mem_max_mib": round(max(mm), 1) if (mm := [s["mem_mib"] for s in a if s.get("mem_mib") is not None]) else None,
                     "mem_avg_pct": round(statistics.mean(mp), 1) if mp else None, "mem_max_pct": round(max(mpa), 1) if mpa else None}
    return out

class DockerSampler:
    def __init__(self, containers, interval=5, pid=None, label="k6 (load generator)"):
        self.containers, self.interval, self.pid, self.label = list(containers), max(2, int(interval)), pid, label
        self.samples, self.errors, self.t0 = [], [], None
        self._stop = threading.Event(); self._th = threading.Thread(target=self._loop, daemon=True)
    def start(self): self.t0 = time.time(); self._th.start(); return self
    def _loop(self):
        last_cpu = None
        while not self._stop.is_set():
            began = time.time()
            rows, err = docker_sample(self.containers)
            t = round(time.time() - self.t0, 1)
            for r in rows: self.samples.append({"t_s": t, **r})
            if err and err not in self.errors: self.errors.append(err)
            if self.pid:
                cs, now = cpu_seconds(self.pid), time.time()
                if cs is not None and last_cpu is not None and now > last_cpu[1]:
                    self.samples.append({"t_s": round(now - self.t0, 1), "series": self.label, "cpu_pct": round(max(0.0, (cs - last_cpu[0]) / (now - last_cpu[1]) * 100), 1), "mem_mib": rss_mib(self.pid), "mem_pct": None})
                if cs is not None: last_cpu = (cs, now)
            self._stop.wait(max(0.0, self.interval - (time.time() - began)))
    def stop(self, steady_window=None):
        self._stop.set(); self._th.join(timeout=60); end = time.time()
        return {"source": "docker_stats", "status": "collected" if self.samples else "unavailable", "containers": self.containers, "interval_seconds": self.interval,
                "start_utc": iso(self.t0), "end_utc": iso(end), "duration_s": round(end - self.t0, 1), "steady_window_s": steady_window,
                "cpu_note": "CPU % follows Docker: 100% = one full core", "errors": self.errors,
                "summary": summarise(self.samples, steady_window), "samples": self.samples}

# ---- cloud sources (azure, aws, dynatrace): post-run query of the run window ----
CLOUD = ("azure", "aws", "dynatrace")
INTERVALS = (60, 300)
# Default (cpu, memory) metrics when a resource does not name its own. None = no safe default (set it in environments.yaml).
AZURE_DEFAULTS = {"microsoft.web/serverfarms": ("CpuPercentage", "MemoryPercentage"), "microsoft.app/containerapps": ("UsageNanoCores", "WorkingSetBytes"),
                  "microsoft.containerservice/managedclusters": ("node_cpu_usage_percentage", "node_memory_working_set_percentage"),
                  "microsoft.dbforpostgresql/flexibleservers": ("cpu_percent", "memory_percent"), "microsoft.dbformysql/flexibleservers": ("cpu_percent", "memory_percent"),
                  "microsoft.sql/servers/databases": ("cpu_percent", "sql_instance_memory_percent"), "microsoft.compute/virtualmachines": ("Percentage CPU", None)}
AWS_DEFAULTS = {"AWS/ECS": ("CPUUtilization", "MemoryUtilization"), "AWS/EC2": ("CPUUtilization", None), "AWS/RDS": ("CPUUtilization", None)}
DT_DEFAULTS = {"HOST": ("builtin:host.cpu.usage", "builtin:host.mem.usage", "percent"),
               "PROCESS_GROUP_INSTANCE": ("builtin:tech.generic.cpu.usage", "builtin:tech.generic.mem.workingSetSize", "bytes")}
MEM_UNITS = {"percent", "bytes", "megabytes"}
ENTITY = r"[A-Z][A-Z_]*-[0-9A-F]+"

def azure_type(rid):
    """'/subscriptions/s/resourceGroups/g/providers/Microsoft.Sql/servers/a/databases/b' -> 'microsoft.sql/servers/databases'"""
    p = str(rid).split("/providers/", 1)[-1].strip("/").split("/")
    return "/".join([p[0]] + p[1::2]).lower() if len(p) >= 3 else ""

def metrics_for(source, r):
    """(cpu_metric, memory_metric, memory_unit) for one configured resource, from its own fields or the defaults."""
    if source == "azure": d = AZURE_DEFAULTS.get(azure_type(r.get("id")), (None, None)) + (None,)
    elif source == "aws": d = AWS_DEFAULTS.get(r.get("namespace"), (None, None)) + ("percent",)
    else: d = DT_DEFAULTS.get(str(r.get("entity", "")).rsplit("-", 1)[0], (None, None, "percent"))
    mem_unit = r.get("memory_unit") or (d[2] if not r.get("memory_metric") else "percent")
    return r.get("cpu_metric") or d[0], r.get("memory_metric") or d[1], mem_unit

def config_problems(n, m):
    """Validation of a cloud monitoring block, used by envconf.check."""
    P, src = [], m.get("source")
    iv = m.get("interval_seconds", 60); st = m.get("settle_seconds", 180)
    if iv not in INTERVALS: P.append(f"{n}: monitoring.interval_seconds must be 60 or 300 for {src}")
    if not isinstance(st, int) or not 0 <= st <= 900: P.append(f"{n}: monitoring.settle_seconds must be a whole number from 0 to 900")
    if src == "aws":
        if not re.fullmatch(r"[a-z]{2}(-[a-z]+)+-\d", str(m.get("region") or "")): P.append(f"{n}: monitoring.region must be an AWS region such as ap-southeast-1")
        if m.get("profile") and not re.fullmatch(r"[A-Za-z0-9_.-]+", str(m["profile"])): P.append(f"{n}: monitoring.profile must be an AWS CLI profile name")
    if src == "dynatrace":
        if not re.fullmatch(r"https://[^/\s@]+(/\S*)?", str(m.get("url") or "")): P.append(f"{n}: monitoring.url must be the https:// address of the Dynatrace environment")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", str(m.get("token_env_var") or "")): P.append(f"{n}: monitoring.token_env_var must be the NAME of the env var holding the API token (like DT_API_TOKEN)")
    rs = m.get("resources")
    if not isinstance(rs, list) or not rs: return P + [f"{n}: monitoring.resources must list the {src} resources to watch"]
    for i, r in enumerate(rs, 1):
        w = f"{n}: monitoring.resources[{i}]"
        if not isinstance(r, dict): P.append(f"{w} must be a mapping"); continue
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.()-]*", str(r.get("name") or "")) or str(r.get("name")).endswith("(load generator)"): P.append(f"{w}.name must be a short label such as toolshop-api")
        if src == "azure" and not re.fullmatch(r"/subscriptions/[^/]+/resourceGroups/[^/]+/providers/[^/]+/[^/]+/[^/]+(/[^/]+/[^/]+)*", str(r.get("id") or ""), re.I):
            P.append(f"{w}.id must be a full Azure resource id (/subscriptions/.../resourceGroups/.../providers/...)")
        if src == "aws":
            if not re.fullmatch(r"[A-Za-z0-9/_.:-]+", str(r.get("namespace") or "")): P.append(f"{w}.namespace must be a CloudWatch namespace such as AWS/ECS")
            dm = r.get("dimensions")
            if not isinstance(dm, dict) or not dm or not all(isinstance(v, (str, int)) for v in dm.values()): P.append(f"{w}.dimensions must map dimension names to values, e.g. {{ClusterName: shop, ServiceName: api}}")
        if src == "dynatrace" and not re.fullmatch(ENTITY, str(r.get("entity") or "")): P.append(f"{w}.entity must be a Dynatrace entity id such as HOST-0123456789ABCDEF")
        if r.get("memory_unit") and r["memory_unit"] not in MEM_UNITS: P.append(f"{w}.memory_unit must be one of {sorted(MEM_UNITS)}")
        cpu, mem, _ = metrics_for(src, r)
        if not cpu and not mem: P.append(f"{w}: no default metrics for this resource type; set cpu_metric and/or memory_metric")
    return P

def run_json(cmd, timeout=120):
    """Run a CLI that prints JSON. Returns (data, error_text_or_None)."""
    exe = shutil.which(cmd[0])
    if not exe: return None, f"{cmd[0]} command not found"
    try: r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: return None, f"{cmd[0]} timed out"
    if r.returncode != 0: return None, ((r.stderr or r.stdout or "").strip().splitlines() or [f"{cmd[0]} failed"])[-1][:200]
    try: return json.loads(r.stdout or "null"), None
    except ValueError: return None, f"{cmd[0]} did not return JSON"

def http_json(url, headers, timeout=60):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r: return json.loads(r.read() or b"null"), None
    except urllib.error.HTTPError as e: return None, f"HTTP {e.code} from {urllib.parse.urlsplit(url).netloc}"
    except (urllib.error.URLError, OSError, ValueError) as e: return None, f"request to {urllib.parse.urlsplit(url).netloc} failed: {str(e)[:120]}"

def epoch(s):
    if isinstance(s, (int, float)): return float(s) / (1000 if s > 1e11 else 1)
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()

def to_cpu(v, unit):
    u = (unit or "percent").lower()
    return v if u == "percent" else v / 1e7 if u == "nanocores" else v / 10 if u == "millicores" else None

def to_mem(v, unit):
    """-> ('mem_pct' or 'mem_mib', value)"""
    u = (unit or "percent").lower()
    return ("mem_pct", v) if u == "percent" else ("mem_mib", v / 1024**2) if u == "bytes" else ("mem_mib", v * 1e6 / 1024**2) if u == "megabytes" else (None, None)

def azure_fetch(m, t_from, t_to):
    """-> ({resource name: {"cpu": [(epoch, pct)], "mem": [(epoch, key, value)]}}, errors)"""
    out, errs, grain = {}, [], "PT1M" if m.get("interval_seconds", 60) == 60 else "PT5M"
    for r in m.get("resources") or []:
        s = out.setdefault(r["name"], {"cpu": [], "mem": []})
        for kind, metric in zip(("cpu", "mem"), metrics_for("azure", r)[:2]):
            if not metric: continue
            data, err = run_json(["az", "monitor", "metrics", "list", "--resource", r["id"], "--metrics", metric, "--start-time", iso(t_from), "--end-time", iso(t_to),
                                  "--interval", grain, "--aggregation", "Average", "--output", "json"])
            if err: errs.append(f"{r['name']} {metric}: {err}"); continue
            for v in (data or {}).get("value") or []:
                unit = v.get("unit")
                for ts in v.get("timeseries") or []:
                    for p in ts.get("data") or []:
                        if p.get("average") is None: continue
                        if kind == "cpu":
                            c = to_cpu(p["average"], unit)
                            if c is None: errs.append(f"{r['name']} {metric}: unit {unit} is not a CPU unit"); break
                            s["cpu"].append((epoch(p["timeStamp"]), c))
                        else:
                            k, x = to_mem(p["average"], unit)
                            if k is None: errs.append(f"{r['name']} {metric}: unit {unit} is not a memory unit"); break
                            s["mem"].append((epoch(p["timeStamp"]), k, x))
    return out, errs

def aws_fetch(m, t_from, t_to):
    out, errs, q, idx = {}, [], [], {}
    for i, r in enumerate(m.get("resources") or []):
        out.setdefault(r["name"], {"cpu": [], "mem": []})
        cpu, mem, mem_unit = metrics_for("aws", r)
        for kind, metric in (("cpu", cpu), ("mem", mem)):
            if not metric: continue
            qid = f"m{i}{kind}"; idx[qid] = (r["name"], kind, mem_unit)
            q.append({"Id": qid, "ReturnData": True, "MetricStat": {"Stat": "Average", "Period": m.get("interval_seconds", 60),
                      "Metric": {"Namespace": r["namespace"], "MetricName": metric, "Dimensions": [{"Name": k, "Value": str(v)} for k, v in r["dimensions"].items()]}}})
    cmd = ["aws", "cloudwatch", "get-metric-data", "--region", m["region"], "--start-time", iso(t_from), "--end-time", iso(t_to),
           "--metric-data-queries", json.dumps(q), "--output", "json"] + (["--profile", m["profile"]] if m.get("profile") else [])
    data, err = run_json(cmd)
    if err: return out, [err]
    for res in (data or {}).get("MetricDataResults") or []:
        name, kind, mem_unit = idx.get(res.get("Id"), (None, None, None))
        if not name: continue
        if not res.get("Values"): errs.append(f"{name} {kind}: no datapoints (check namespace, metric and dimensions)")
        for t, v in zip(res.get("Timestamps") or [], res.get("Values") or []):
            if kind == "cpu": out[name]["cpu"].append((epoch(t), v))
            else: k, x = to_mem(v, mem_unit); out[name]["mem"].append((epoch(t), k, x))
    return out, errs

def dynatrace_fetch(m, t_from, t_to):
    out, errs = {}, []
    token = os.environ.get(m.get("token_env_var") or "")
    if not token: return out, [f"env var {m.get('token_env_var')} (Dynatrace API token) is not set"]
    base = str(m["url"]).rstrip("/"); res = "1m" if m.get("interval_seconds", 60) == 60 else "5m"
    for r in m.get("resources") or []:
        s = out.setdefault(r["name"], {"cpu": [], "mem": []})
        cpu, mem, mem_unit = metrics_for("dynatrace", r)
        for kind, metric in (("cpu", cpu), ("mem", mem)):
            if not metric: continue
            qs = urllib.parse.urlencode({"metricSelector": metric, "entitySelector": f'entityId("{r["entity"]}")', "resolution": res,
                                         "from": int(t_from * 1000), "to": int(t_to * 1000)})
            data, err = http_json(f"{base}/api/v2/metrics/query?{qs}", {"Authorization": f"Api-Token {token}", "Accept": "application/json"})
            if err: errs.append(f"{r['name']} {metric}: {err}"); continue
            for series in ((data or {}).get("result") or [{}])[0].get("data") or []:
                for t, v in zip(series.get("timestamps") or [], series.get("values") or []):
                    if v is None: continue
                    if kind == "cpu": s["cpu"].append((epoch(t), v))
                    else: k, x = to_mem(v, mem_unit); s["mem"].append((epoch(t), k, x))
    return out, errs

FETCH = {"azure": azure_fetch, "aws": aws_fetch, "dynatrace": dynatrace_fetch}

def to_samples(series, t0, t_end, iv=60):
    """Merge per-resource cpu/mem points into monitoring.json samples (t_s relative to the run start; buckets outside the run are dropped)."""
    rows = {}
    for name, s in series.items():
        for t, c in s["cpu"]: rows.setdefault((name, t), {})["cpu_pct"] = round(c, 1)
        for t, k, x in s["mem"]: rows.setdefault((name, t), {})[k] = round(x, 2)
    out = []
    for (name, t), v in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if t > t_end or t + iv <= t0: continue
        out.append({"t_s": round(max(0.0, t - t0), 1), "series": name, "cpu_pct": v.get("cpu_pct"), "mem_mib": v.get("mem_mib"), "mem_pct": v.get("mem_pct")})
    return out

def cloud_query(m, t0, t_end):
    """Query the run window, padded by one interval before the start so the first bucket is included."""
    iv = m.get("interval_seconds", 60)
    return FETCH[m["source"]](m, (t0 // iv) * iv - iv, t_end + iv)

def cloud_ready(m):
    end = time.time(); series, errs = cloud_query(m, end - 900, end)
    if errs: return False, "; ".join(errs)[:300]
    if not any(s["cpu"] or s["mem"] for s in series.values()): return False, "no datapoints in the last 15 minutes"
    return True, ""

class CloudSampler:
    """Samples the load generator locally during the run; after the run, waits for and queries the cloud metrics for the run window."""
    def __init__(self, cfg, pid=None, label="k6 (load generator)"):
        self.cfg, self.local = dict(cfg), DockerSampler([], 5, pid=pid, label=label)
    def start(self): self.local.start(); self.t0 = self.local.t0; return self
    def stop(self, steady_window=None):
        loc = self.local.stop(steady_window); end = time.time(); src = self.cfg["source"]; iv = self.cfg.get("interval_seconds", 60)
        deadline = end + int(self.cfg.get("settle_seconds", 180))
        print(f"MONITORING: waiting for {src} metrics of the run window (up to {self.cfg.get('settle_seconds', 180)} s)", flush=True)
        while True:
            series, errs = cloud_query(self.cfg, self.t0, end)
            last = [max([p[0] for p in s["cpu"]] + [p[0] for p in s["mem"]] or [0]) for s in series.values()]
            if errs and not any(last): break
            if last and min(last) >= end - 2 * iv or time.time() >= deadline: break
            time.sleep(min(30, max(1, deadline - time.time())))
        if last and min(last) < end - 2 * iv: errs.append("metrics for the end of the run had not arrived yet; the last minutes may be missing")
        cloud = to_samples(series, self.t0, end, iv)
        samples = sorted(cloud + loc["samples"], key=lambda s: s["t_s"])
        names = ", ".join(r["name"] for r in self.cfg.get("resources") or [])
        return {"source": src, "status": "collected" if cloud else "unavailable", "resources": names, "interval_seconds": iv,
                "start_utc": loc["start_utc"], "end_utc": iso(end), "duration_s": round(end - self.t0, 1), "steady_window_s": steady_window,
                "cpu_note": f"{src} CPU % as the provider reports it (percent of the resource's capacity; Azure NanoCores/MilliCores converted to 100% = one core); load generator: 100% = one core. Memory in MiB, or % where the provider reports a percentage",
                "errors": errs + loc["errors"], "summary": summarise(samples, steady_window), "samples": samples}

def ready(m):
    """Preflight for a monitoring block. Returns (ok, reason)."""
    if m.get("source") == "docker_stats": return docker_ready(m.get("containers") or [])
    if m.get("source") in CLOUD: return cloud_ready(m)
    return False, f"collector for '{m.get('source')}' is not built yet"

def start_sampler(m, pid=None, label="k6 (load generator)"):
    if m.get("source") in CLOUD: return CloudSampler(m, pid=pid, label=label).start()
    return DockerSampler(m.get("containers") or [], m.get("interval_seconds", 5), pid=pid, label=label).start()

def main():
    if len(sys.argv) != 3 or sys.argv[1] != "check": sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import envconf
    name, env = envconf.get_env(sys.argv[2])
    if env is None: sys.exit("No environments.yaml or active environment")
    m = env.get("monitoring") or {}
    print(f"Environment '{name}': monitoring source = {m.get('source')}")
    if m.get("source") in CLOUD:
        P = config_problems(name, m)
        if P: sys.exit("PROBLEM: " + "; ".join(P))
        series, errs = cloud_query(m, time.time() - 900, time.time())
        for n, s in series.items():
            c = [p[1] for p in s["cpu"]]; mm = [p for p in s["mem"]]
            print(f"  {n:<28} {len(c)} CPU points" + (f", last {c[-1]:.1f}%" if c else "") + f"; {len(mm)} memory points" + (f", last {mm[-1][2]:.1f} {'%' if mm[-1][1] == 'mem_pct' else 'MiB'}" if mm else ""))
        ok = not errs and any(s["cpu"] or s["mem"] for s in series.values())
        print(f"OK: {m['source']} metrics readable." if ok else f"PROBLEM: {'; '.join(errs) or 'no datapoints in the last 15 minutes'}")
        sys.exit(0 if ok else 1)
    if m.get("source") != "docker_stats": print("Nothing to check for this source."); return
    rows, err = docker_sample(m.get("containers") or [])
    for r in rows: print(f"  {r['series']:<28} CPU {r['cpu_pct']:>6.1f}%   memory {r['mem_mib']:>8.1f} MiB")
    print("OK: Docker stats readable." if not err and rows else f"PROBLEM: {err or 'no rows returned'}")
    sys.exit(0 if (rows and not err) else 1)

if __name__ == "__main__": main()
