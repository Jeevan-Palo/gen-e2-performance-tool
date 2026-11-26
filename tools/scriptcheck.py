#!/usr/bin/env python3
"""Validate generated load scripts (k6, JMeter, or Gatling) against brd.yaml and api-catalogue.yaml.
Usage: python tools/scriptcheck.py <project_dir> [--engine k6|jmeter|gatling]
Requires PyYAML.
"""
import sys, os, re, subprocess, argparse, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf

SECRETS = [
    re.compile(r"Bearer\s+[A-Za-z0-9\-_\.=]{20,}"),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"(?i)(password|passwd|secret|api[_-]?key)['\"]?\s*[:=]\s*['\"][^'\"\s]{4,}['\"]"),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--engine", choices=["k6", "jmeter", "gatling"])
    a = ap.parse_args()
    d = a.project.rstrip("/")
    _, env = envconf.get_env(d) if os.path.exists(envconf.path(d)) else (None, {})
    engine = str(a.engine or (env or {}).get("engine") or "k6").strip().lower()

    if engine == "k6":
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "k6check.py"), d])
        sys.exit(r.returncode)

    P = []
    brd_p, cat_p = os.path.join(d, "brd.yaml"), os.path.join(d, "api-catalogue.yaml")
    for p in (brd_p, cat_p):
        if not os.path.exists(p):
            P.append(f"Missing file: {p}")
    script_map = {
        "jmeter": os.path.join(d, "jmeter", "test-plan.jmx"),
        "gatling": os.path.join(d, "gatling", "LoadSimulation.scala"),
    }
    sp = script_map[engine]
    if not os.path.exists(sp):
        P.append(f"Missing {engine} script: {sp}")
    if P:
        print(f"ISSUES to fix ({len(P)}):")
        for i, x in enumerate(P, 1):
            print(f"  {i}. {x}")
        sys.exit(1)

    brd = yaml.safe_load(open(brd_p, encoding="utf-8")) or {}
    cat = yaml.safe_load(open(cat_p, encoding="utf-8")) or {}
    text = open(sp, encoding="utf-8").read()

    if "BASE_URL" not in text:
        P.append(f"{engine} script must parameterize target host via BASE_URL")
    for rx in SECRETS:
        if rx.search(text):
            P.append(f"{engine} script contains a hardcoded secret/token; use environment variables")

    active_tx = {t.get("id") for t in (brd.get("transactions") or []) if t.get("id")}
    for api in cat.get("apis") or []:
        if api.get("transaction") in active_tx and api.get("safe_to_load") not in ("no", "conditional"):
            if api["id"] not in text:
                P.append(f"Catalogue API {api['id']} is not referenced in {sp}")

    if P:
        print(f"ISSUES to fix ({len(P)}):")
        for i, x in enumerate(P, 1):
            print(f"  {i}. {x}")
        sys.exit(1)
    print(f"OK: {engine} script matches the BRD and catalogue.")

if __name__ == "__main__":
    main()
