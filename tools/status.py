#!/usr/bin/env python3
"""Where does a project stand? Works it out from the files and the other tools' checks, and says what to do next.
Usage: python tools/status.py <project_dir> [--json]
Exit code 0 only when every stage is done. Requires PyYAML.
"""
from pathlib import Path
import sys, os, re, json, shutil, subprocess, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf, brdexport
T = os.path.dirname(os.path.abspath(__file__))

def run(tool, *args):
    r = subprocess.run([sys.executable, os.path.join(T, tool), *args], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()

def mtime(p): return os.path.getmtime(p) if os.path.exists(p) else 0

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    d = sys.argv[1].rstrip("/"); as_json = "--json" in sys.argv; P = d
    st = []
    add = lambda n, name, ok, detail, nxt: st.append({"n": n, "name": name, "done": ok, "detail": detail, "next": nxt})
    brdp = os.path.join(d, "brd.yaml"); brd = yaml.safe_load(open(brdp, encoding="utf-8")) or {} if os.path.exists(brdp) else {}
    ok, out = run("brd.py", "check", brdp) if os.path.exists(brdp) else (False, "brd.yaml does not exist")
    open_items_proceed = str((brd.get("meta") or {}).get("open_items_decision", "")).strip().lower() == "proceed_with_open_items"
    brd_done = ok or open_items_proceed
    docx = brdexport.docx_path(d, brd); envp = envconf.path(d)
    doc_ok = os.path.exists(docx) and mtime(docx) >= max(mtime(brdp), mtime(envp))
    need_doc = brd_done and not doc_ok and shutil.which("pandoc") is not None
    tpm, tph = os.path.join(d, "test-plan.md"), os.path.join(d, "test-plan.html")
    plan_ok = min(mtime(tpm), mtime(tph)) >= max(mtime(brdp), mtime(envp)) and os.path.exists(tpm) and os.path.exists(tph)
    need_plan = brd_done and not plan_ok
    detail = "all must-have parameters present" if ok else ("must-have gaps recorded and user approved proceeding" if open_items_proceed else out.splitlines()[0] + (f" (first: {out.splitlines()[1].strip()})" if len(out.splitlines()) > 1 else ""))
    if brd_done: detail += f"; client Word file {'is current: ' + os.path.relpath(docx, d) if doc_ok else ('missing or older than the BRD' if need_doc else 'not built (pandoc is not installed)')}"
    if brd_done: detail += f"; test plan {'is current: test-plan.md and test-plan.html' if plan_ok else 'missing or older than the BRD or environment'}"
    add(1, "BRD complete", brd_done and not need_doc and not need_plan, detail,
        f"Terminal: python tools/testplan.py {P}   (builds test-plan.md and test-plan.html; mandatory once the BRD is done, rebuild after any BRD or environment change)" if need_plan else
        f"Terminal: python tools/brdexport.py {P}   (builds the Word file for the client; show its path and counts, then continue)" if need_doc else
        f"Copilot: /perf-start-project (new project), then \"Sources are ready. Run perf-requirements-intake, then perf-brd-builder.\"" if not os.path.exists(brdp) else "Copilot: continue perf-requirements-intake and answer its questions, then run perf-brd-builder")
    name, env = envconf.get_env(d) if os.path.exists(envconf.path(d)) else (None, None)
    if env is None: add(2, "Environment defined", False, "environments.yaml missing or no active environment", "Copy templates/environments.template.yaml to environments.yaml and fill it in; only you set authorisation")
    else:
        ok, out = run("envconf.py", "check", d); blocked = env.get("authorisation") in (None, "", "not_confirmed")
        add(2, "Environment defined", ok and not blocked, f"{name}: {env.get('base_url')}, authorisation {env.get('authorisation')}, monitoring {(env.get('monitoring') or {}).get('source')}" + ("; runs are BLOCKED until authorisation is set by you" if blocked else ""),
            "Fix environments.yaml (python tools/envconf.py check " + P + "); only you change the authorisation value")
    catp = os.path.join(d, "api-catalogue.yaml")
    ok, out = run("catalogue.py", "check", catp) if os.path.exists(catp) else (False, "api-catalogue.yaml does not exist")
    add(3, "API catalogue ready", ok, "catalogue passes its checks" if ok else out.splitlines()[0], f"Copilot: /perf-build-catalogue Project: {P.split('projects/')[-1]}")
    tcp = os.path.join(d, "target-check.json"); tc = json.load(open(tcp)) if os.path.exists(tcp) else None
    tc_ok = bool(tc and tc.get("environment") == name and tc.get("calls_differ") == 0 and tc.get("calls_ok", 0) > 0 and mtime(tcp) >= mtime(catp))
    add(4, "Target answers the catalogue", tc_ok, ("no check yet" if not tc else f"{tc.get('calls_ok')} ok, {tc.get('calls_differ')} differ, {tc.get('calls_skipped')} skipped on {tc.get('environment')}" + ("; catalogue changed since" if mtime(tcp) < mtime(catp) else "")), f"Terminal: python tools/targetcheck.py {P}")
    eng = str((env or {}).get("engine") or "k6").strip().lower()
    scr_rel = {"k6": "k6/script.js", "jmeter": "jmeter/test-plan.jmx", "gatling": "gatling/LoadSimulation.scala"}.get(eng, "k6/script.js")
    scr = os.path.join(d, scr_rel)
    chk_tool = {"k6": "k6check.py", "jmeter": "jmetercheck.py"}.get(eng, "scriptcheck.py")
    ok, out = run(chk_tool, d) if os.path.exists(scr) else (False, f"{scr_rel} does not exist")
    add(5, f"{eng} script matches BRD and catalogue", ok, f"script passes {chk_tool[:-3]}" if ok else out.splitlines()[0], f"Copilot: /perf-build-script Project: {P.split('projects/')[-1]}")
    runs = []
    rd = os.path.join(d, "runs")
    for r in sorted(os.listdir(rd)) if os.path.isdir(rd) else []:
        f = os.path.join(rd, r, "run.json")
        if os.path.exists(f):
            j = json.load(open(f))
            if j.get("env") == name: runs.append((r, j, mtime(f)))
    sm = [x for x in runs if x[1]["profile"] == "smoke" and x[1]["outcome"] == "passed" and x[2] >= mtime(scr)]
    run_tool = {"k6": "runk6.py", "jmeter": "runjmeter.py"}.get(eng, "runload.py")
    add(6, "Smoke run passed (current script)", bool(sm), f"{len(sm)} passed smoke run(s) after the latest script" if sm else "none yet", f"Terminal: python tools/{run_tool} {P} --profile smoke")
    pm = re.search(r"\d[\d,]*", str((brd.get("workload") or {}).get("peak_concurrent_users", ""))); peak = int(pm.group(0).replace(",", "")) if pm else 0
    cap = int((env or {}).get("max_vus", 0) or 0)
    rp = envconf.plan(env)
    done_outcomes = ("passed", "thresholds_failed") if rp and rp["pack_if_targets_missed"] else ("passed",)
    good = [x for x in runs if x[1]["profile"] == "load" and x[1]["outcome"] in done_outcomes and x[2] >= mtime(scr)]
    best = max([x[1]["vus"] for x in good] or [0]); goal = min(peak or cap, cap) if cap else peak
    missed = any(x[1]["outcome"] == "thresholds_failed" for x in good)
    if rp and rp["load_steps"]:
        goal = rp["load_steps"][-1]; nxt_vus = next((s for s in rp["load_steps"] if s > best), goal)
        hint = f"(approved run plan: steps {rp['load_steps']})"; ru, sd, rdn = rp["ramp_up"], rp["steady"], rp["ramp_down"]
    else:
        nxt_vus = max(1, min(5 if best == 0 else best * 2, goal or 5)); ru, sd, rdn = "30s", "3m", "30s"
        hint = f"(you choose users and durations; the BRD says: {(brd.get('workload') or {}).get('peak_window', 'n/a')})"
    add(7, "Load stepped up to the peak", bool(good) and best >= goal > 0, f"highest completed load run: {best} users" + (" (targets missed; shown as Not met in the report)" if missed else "") + f"; peak in BRD: {peak or 'not stated'}; environment limit: {cap}",
        f"Terminal: python tools/{run_tool} {P} --profile load --vus {nxt_vus} --ramp-up {ru} --steady {sd} --ramp-down {rdn}   {hint}")
    top = sorted(good, key=lambda x: (x[1]["vus"], x[0]))[-1] if good else None
    rep = bool(top and os.path.exists(os.path.join(rd, top[0], "report.html")))
    add(8, "Report for the highest run", rep, f"report for {top[0]}" if rep else "no report yet", f"python tools/report.py {P} --run {top[0] if top else '<run-id>'}")
    cp = os.path.join(d, "client-pack")
    pack = bool(top and os.path.isdir(cp) and any(top[0] in x for x in os.listdir(cp)))
    add(9, "Client pack built", pack, "pack exists for the highest run" if pack else "not built", f"Copilot: /perf-build-pack Project: {P.split('projects/')[-1]}  (read the cover before sharing)")
    first = next((s for s in st if not s["done"]), None)
    if as_json: print(json.dumps({"project": d, "environment": name, "stages": st, "next": first}, indent=1)); sys.exit(0 if not first else 1)
    print(f"Project: {d}   Environment: {name or 'none'}")
    for s in st: print(f"  [{'x' if s['done'] else ' '}] {s['n']}. {s['name']}: {s['detail']}")
    print("\nALL STAGES DONE." if not first else f"\nNEXT (stage {first['n']}): {first['next']}")
    sys.exit(0 if not first else 1)

if __name__ == "__main__": main()


# --- intake-and-test-plan status hook ---
def check_discovery_and_plan_artifacts(project_dir: Path) -> dict:
    """Report optional/recommended discovery merge and test-plan.md status without breaking legacy projects."""
    p = Path(project_dir)
    har_files = sorted(p.glob("sources/*.har")) + sorted(p.glob("*.har"))
    discovered = p / "discovered-api-catalogue.yaml"
    catalogue = p / "api-catalogue.yaml"
    test_plan = p / "test-plan.md"

    return {
        "har_capture_count": len(har_files),
        "discovered_catalogue_exists": discovered.exists(),
        "api_catalogue_exists": catalogue.exists(),
        "test_plan_exists": test_plan.exists(),
        "recommended_discovery_cmd": (
            f"python tools/discover_merge.py {' '.join(str(h) for h in har_files)} "
            f"--out {discovered}"
            if len(har_files) > 1 and not discovered.exists()
            else None
        ),
        "recommended_test_plan_cmd": (
            f"python tools/testplan.py {p}"
            if catalogue.exists() and not test_plan.exists()
            else None
        ),
    }
