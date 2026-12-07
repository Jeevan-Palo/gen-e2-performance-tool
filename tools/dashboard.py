#!/usr/bin/env python3
"""Business (client) dashboard data for one project, as JSON. Read-only: writes nothing and sends no request.
Usage: python tools/dashboard.py <project_dir>
       python tools/dashboard.py --list            (projects under projects/ that have a brd.yaml)
Every verdict, requirement result, breaking point and recommendation comes from tools/report.py and tools/clientpack.py,
so the dashboard always says what the execution report and the client pack say. Requires PyYAML.
"""
import sys, os, re, json, glob, subprocess, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf, report as rep, clientpack as cp

T = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(T)

def list_projects():
    return [os.path.relpath(os.path.dirname(p), ROOT).replace(os.sep, "/") for p in sorted(glob.glob(os.path.join(ROOT, "projects", "*", "*", "brd.yaml")))
            if "/_" not in p.replace(os.sep, "/")]

def build_run(d, rid):
    """report.build for one run; None when it cannot be judged (e.g. no summary.json)."""
    try: return rep.build(d, rid)[1]
    except (SystemExit, OSError, KeyError, ValueError) as e: return {"error": str(e) or type(e).__name__}

def stages(d):
    r = subprocess.run([sys.executable, os.path.join(T, "status.py"), d, "--json"], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except ValueError: return {"stages": [], "next": None, "error": (r.stdout + r.stderr).strip()[:300]}

def pack_info(d):
    root = os.path.join(d, "client-pack"); out = {"folder": None, "zip": None, "created_utc": None, "selected_run": None, "word_file": None}
    if not os.path.isdir(root): return out
    word = sorted(f for f in os.listdir(root) if f.startswith("brd-confirmation") and f.endswith(".docx"))
    if word: out["word_file"] = "client-pack/" + word[-1]
    packs = sorted((os.path.getmtime(os.path.join(root, f, "manifest.json")), f) for f in os.listdir(root) if os.path.exists(os.path.join(root, f, "manifest.json")))
    if packs:
        f = packs[-1][1]; m = json.load(open(os.path.join(root, f, "manifest.json")))
        out.update(folder=f"client-pack/{f}/index.html", zip=f"client-pack/{f}.zip" if os.path.exists(os.path.join(root, f + ".zip")) else None,
                   created_utc=m.get("created_utc"), selected_run=m.get("selected_run"))
    return out

def build(d):
    d = d.rstrip("/")
    if not os.path.exists(os.path.join(d, "brd.yaml")): raise SystemExit(f"No brd.yaml in {d}")
    brd = yaml.safe_load(open(os.path.join(d, "brd.yaml"), encoding="utf-8")) or {}
    meta, wl = brd.get("meta") or {}, brd.get("workload") or {}
    cfg = envconf.load(d) or {}; env_name = cfg.get("active"); env = (cfg.get("environments") or {}).get(env_name) or {}
    pm = re.search(r"\d[\d,]*", str(wl.get("peak_concurrent_users", ""))); peak = int(pm.group(0).replace(",", "")) if pm else 0
    tx_names = {t.get("id"): t.get("name") for t in (brd.get("transactions") or [])}
    runs, hist = [], []
    for rid, j in cp.list_runs(d, env_name):
        F = build_run(d, rid); ok = F and "error" not in F
        M = F["M"] if ok else {}
        n, rate, failed, _ = rep.req_stats(M)
        runs.append({"id": rid, "profile": j.get("profile"), "vus": j.get("vus"), "start_utc": j.get("start_utc"), "end_utc": j.get("end_utc"),
                     "outcome": rep.outcome_label(j.get("outcome"))[0], "verdict": cp.VERDICT.get(F["vcls"]) if ok else None,
                     "requests": n, "error_rate": failed, "rate_per_s": rate,
                     "p95": {r["id"]: r["p95"] for r in F["rows"]} if ok else {}, "has_report": os.path.exists(os.path.join(d, "runs", rid, "report.html"))})
        if ok: hist.append((rid, j, M, F))
    rp = envconf.plan(env) if env else None
    try: sel_id = cp.choose(cp.list_runs(d, env_name), peak, None, bool(rp and rp["pack_if_targets_missed"]))[0]
    except SystemExit: sel_id = next((h[0] for h in sorted(hist, key=lambda x: (x[1].get("vus", 0), x[0]), reverse=True) if h[1].get("profile") == "load"), None)
    F = next((h[3] for h in hist if h[0] == sel_id), None)
    headline = None
    if F:
        headline = {"run": sel_id, "vus": F["run"].get("vus"), "verdict": cp.VERDICT[F["vcls"]], "title": F["vtxt"], "detail": F["vsub"],
                    "requirements": [{"id": x["r"].get("id"), "transaction": x["r"].get("transaction"), "metric": x["r"].get("metric"), "target": x["r"].get("target"),
                                      "percentile": x["r"].get("percentile"), "priority": x["r"].get("priority"), "status": x["status"], "measured": x["measured"], "note": x["note"]} for x in F["res"]],
                    "transactions": [{"id": r["id"], "name": tx_names.get(r["id"]), "share": F["share"].get(r["id"]), "p95": r["p95"], "p99": r["p99"],
                                      "target_p95": r.get("t95"), "target_p99": r.get("t99")} for r in F["rows"]],
                    "findings": F["findings"], "limitations": F["lim"],
                    "breaking_points": cp.breaking_points(hist), "recommendations": cp.recommendations(d, F, hist, peak)}
    st = stages(d)
    cat = {}
    cpath = os.path.join(d, "api-catalogue.yaml")
    if os.path.exists(cpath):
        apis = (yaml.safe_load(open(cpath, encoding="utf-8")) or {}).get("apis") or []
        cat = {"apis": len(apis), "safe_to_load": sum(1 for a in apis if str(a.get("safe_to_load")).lower() in ("yes", "true")), "transactions_mapped": len({a.get("transaction") for a in apis if a.get("transaction")})}
    return {"format": "perf-harness-dashboard", "version": 1, "project": os.path.relpath(os.path.abspath(d), ROOT).replace(os.sep, "/"),
            "client": meta.get("client"), "application": meta.get("application"), "brd": {"version": meta.get("version"), "status": meta.get("status"), "prepared_by": meta.get("prepared_by")},
            "purpose": brd.get("purpose"), "peak_users": peak, "peak_text": wl.get("peak_concurrent_users"), "workload_basis": wl.get("basis"),
            "environment": {"name": env_name, "type": env.get("type"), "base_url": env.get("base_url"), "engine": env.get("engine") or "k6", "authorisation": env.get("authorisation"),
                            "max_vus": env.get("max_vus"), "monitoring": (env.get("monitoring") or {}).get("source")},
            "stages": [{"n": s["n"], "name": s["name"], "done": s["done"], "detail": s["detail"]} for s in st.get("stages") or []],
            "next": (st.get("next") or {}).get("next") if st.get("next") else None,
            "headline": headline, "runs": runs, "catalogue": cat,
            "transactions": [{"id": t.get("id"), "name": t.get("name"), "share": t.get("traffic_share")} for t in brd.get("transactions") or []],
            "open_items": [{"question": o.get("question"), "owner": o.get("owner"), "due": o.get("due")} for o in brd.get("open_items") or [] if str(o.get("status", "")).lower() == "open" and o.get("question")],
            "risks": [{"type": r.get("type"), "description": r.get("description"), "owner": r.get("owner"), "impact": r.get("impact")} for r in brd.get("risks") or []],
            "scope_out": [str(x) for x in brd.get("scope_out") or []],
            "approvals": [{"role": a.get("role"), "name": a.get("name"), "decision": a.get("decision"), "date": a.get("date")} for a in brd.get("approvals") or []],
            "pack": pack_info(d)}

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "--list": print(json.dumps({"projects": list_projects()})); return
    d = sys.argv[1] if os.path.isabs(sys.argv[1]) or os.path.exists(sys.argv[1]) else os.path.join(ROOT, sys.argv[1])
    print(json.dumps(build(d), indent=1, default=str))

if __name__ == "__main__": main()
