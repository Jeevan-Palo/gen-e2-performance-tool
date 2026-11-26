#!/usr/bin/env python3
"""Unified safe load runner supporting k6, JMeter, and Gatling across local and Kubernetes modes.
Usage: python tools/runload.py <project_dir> --profile smoke|load [--vus N] [--ramp-up 30s] [--steady 3m] [--ramp-down 30s] [--env NAME] [--force-step]
Requires PyYAML.
"""
import sys, os, re, json, shutil, subprocess, argparse, datetime, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf

def secs(s):
    m = re.fullmatch(r"(\d+)(s|m)", s)
    if not m:
        sys.exit(f"Bad duration '{s}', use e.g. 30s or 3m")
    return int(m.group(1)) * (60 if m.group(2) == "m" else 1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--profile", required=True, choices=["smoke", "load"])
    ap.add_argument("--vus", type=int, default=5)
    ap.add_argument("--ramp-up", default="30s")
    ap.add_argument("--steady", default="3m")
    ap.add_argument("--ramp-down", default="30s")
    ap.add_argument("--env")
    ap.add_argument("--force-step", action="store_true")
    ap.add_argument("--engine", choices=["k6", "jmeter", "gatling"])
    ap.add_argument("--mode", choices=["local", "kubernetes"])
    a = ap.parse_args()
    d = a.project.rstrip("/")
    ename, env = envconf.get_env(d, a.env)
    if env is None:
        sys.exit("No active environment found in environments.yaml.")
    engine = str(a.engine or env.get("engine") or "k6").strip().lower()
    mode = str(a.mode or env.get("execution_mode") or "local").strip().lower()

    if engine == "k6" and mode == "local":
        cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "runk6.py"),
               d, "--profile", a.profile, "--vus", str(a.vus),
               "--ramp-up", a.ramp_up, "--steady", a.steady, "--ramp-down", a.ramp_down]
        if a.env:
            cmd += ["--env", a.env]
        if a.force_step:
            cmd.append("--force-step")
        sys.exit(subprocess.run(cmd).returncode)

    if env.get("authorisation") == "not_confirmed":
        sys.exit(f"Environment '{ename}': authorisation is 'not_confirmed', refusing to run.")
    cap_vus = int(env.get("max_vus", 5))
    vus = 1 if a.profile == "smoke" else a.vus
    if vus > cap_vus and a.profile == "load":
        sys.exit(f"{vus} users exceeds max_vus={cap_vus} of environment '{ename}'.")

    chk = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scriptcheck.py"), d, "--engine", engine])
    if chk.returncode != 0:
        sys.exit("scriptcheck failed; aborting run.")

    rid = f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{ename}-{engine}-{a.profile}-{vus}vu"
    rd = os.path.join(d, "runs", rid)
    os.makedirs(rd, exist_ok=True)
    base = str(env["base_url"]).rstrip("/")
    total_sec = secs(a.ramp_up) + secs(a.steady) + secs(a.ramp_down)

    if mode == "kubernetes":
        manifest = os.path.join(d, engine, "k8s-load-job.yaml")
        if not os.path.exists(manifest):
            sys.exit(f"Missing Kubernetes job manifest: {manifest}")
        cmd = ["kubectl", "apply", "-f", manifest]
    elif engine == "jmeter":
        jbin = shutil.which("jmeter")
        if not jbin:
            sys.exit("jmeter binary not found on PATH.")
        cmd = [jbin, "-n", "-t", os.path.join(d, "jmeter", "test-plan.jmx"),
               f"-JBASE_URL={base}", f"-JVUS={vus}", f"-JRAMP_UP={secs(a.ramp_up)}",
               f"-JDURATION={total_sec}", "-l", os.path.join(rd, "results.jtl"),
               "-e", "-o", os.path.join(rd, "html-report")]
    elif engine == "gatling":
        gbin = shutil.which("gatling.sh") or shutil.which("gatling")
        if not gbin:
            sys.exit("gatling binary not found on PATH.")
        cmd = [gbin, "-sf", os.path.join(d, "gatling"), "-s", "LoadSimulation", "-rf", os.path.join(rd, "html-report")]

    print(f"Run {rid} -> {ename} {base} ({engine}/{mode}, {vus} VU)")
    rc = subprocess.run(cmd, env={**os.environ, "BASE_URL": base, "VUS": str(vus), "PROFILE": a.profile}).returncode
    json.dump({"run_id": rid, "engine": engine, "mode": mode, "profile": a.profile, "vus": vus,
               "env": ename, "target": base, "exit_code": rc,
               "outcome": "passed" if rc == 0 else "error"}, open(os.path.join(rd, "run.json"), "w"), indent=2)
    sys.exit(0 if rc == 0 else 1)

if __name__ == "__main__":
    main()
