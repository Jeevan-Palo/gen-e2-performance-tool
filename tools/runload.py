#!/usr/bin/env python3
"""Unified safe load runner for k6, JMeter and Gatling.
Local k6 runs are handed to tools/runk6.py and local JMeter runs to tools/runjmeter.py (all guards, thresholds, monitoring and the report).
Gatling runs use the same guards as runk6.py (authorisation, max_vus, max_run_minutes, smoke first, step rule); Gatling has no thresholds, monitoring or report yet.
Kubernetes execution is not built: `kubectl apply` only submits a job and cannot tell whether the test passed, so it is refused.
Usage: python tools/runload.py <project_dir> --profile smoke|load [--vus N] [--ramp-up 30s] [--steady 3m] [--ramp-down 30s] [--env NAME] [--force-step]
Requires PyYAML.
"""
import sys, os, json, shutil, subprocess, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf, runk6

HERE = os.path.dirname(os.path.abspath(__file__))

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

    if mode == "kubernetes":
        sys.exit("Kubernetes execution is not built: `kubectl apply` only submits the job, so the run outcome and UTC window cannot be recorded. "
                 "Set execution_mode: local in environments.yaml, or run the job yourself outside the harness.")

    if engine in ("k6", "jmeter"):
        cmd = [sys.executable, os.path.join(HERE, "runk6.py" if engine == "k6" else "runjmeter.py"),
               d, "--profile", a.profile, "--vus", str(a.vus),
               "--ramp-up", a.ramp_up, "--steady", a.steady, "--ramp-down", a.ramp_down]
        if a.env:
            cmd += ["--env", a.env]
        if a.force_step:
            cmd.append("--force-step")
        sys.exit(subprocess.run(cmd).returncode)

    ename, env, auth, base, cap_vus, vus = runk6.guard(d, a)
    chk = subprocess.run([sys.executable, os.path.join(HERE, "scriptcheck.py"), d, "--engine", engine])
    if chk.returncode != 0:
        sys.exit("scriptcheck failed; aborting run.")
    gbin = shutil.which("gatling.sh") or shutil.which("gatling")
    if not gbin:
        sys.exit("gatling binary not found on PATH.")

    rid = f"{runk6.utcnow().strftime('%Y%m%dT%H%M%SZ')}-{ename}-{engine}-{a.profile}-{vus}vu"
    rd = os.path.join(d, "runs", rid)
    os.makedirs(rd)
    cmd = [gbin, "-sf", os.path.join(d, "gatling"), "-s", "LoadSimulation", "-rf", os.path.join(rd, "html-report")]
    print(f"Run {rid} -> {ename} {base} ({engine}, {vus} user(s)), authorisation: {auth}")
    start = runk6.utcnow()
    rc = subprocess.run(cmd, env={**os.environ, "BASE_URL": base, "VUS": str(min(vus, cap_vus)), "PROFILE": a.profile,
                                  "RAMP_UP": a.ramp_up, "STEADY": a.steady, "RAMP_DOWN": a.ramp_down}).returncode
    end = runk6.utcnow()
    run = {"run_id": rid, "engine": engine, "profile": a.profile, "vus": vus, "ramp_up": a.ramp_up, "steady": a.steady, "ramp_down": a.ramp_down,
           "env": ename, "env_type": env.get("type"), "authorisation": auth, "target": base, "start_utc": runk6.iso(start), "end_utc": runk6.iso(end),
           "exit_code": rc, "outcome": "passed" if rc == 0 else "error", "command": " ".join(cmd),
           "monitoring": {"source": "none", "status": "not_built", "samples": 0, "note": "monitoring is not built for Gatling runs"}}
    with open(os.path.join(rd, "run.json"), "w") as f:
        json.dump(run, f, indent=2)
    print(f"\nOUTCOME: {run['outcome']} (gatling exit {rc}). Window {run['start_utc']} to {run['end_utc']}. Saved in {rd}")
    print("REPORT: not built for Gatling; see html-report/ in the run folder.")
    sys.exit(0 if rc == 0 else 1)

if __name__ == "__main__":
    main()
