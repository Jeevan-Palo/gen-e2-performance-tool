#!/usr/bin/env python3
"""Generate a versioned Performance Test Plan (test-plan.md and test-plan.html) from project artifacts."""

from __future__ import annotations

import argparse
import html
import re
from datetime import datetime, timezone
from pathlib import Path
import sys
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand  # noqa: E402


def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _fmt_list(items: object, fallback: str = "None specified") -> str:
    if isinstance(items, list) and items:
        return ", ".join(str(x) for x in items)
    if isinstance(items, str) and items.strip():
        return items.strip()
    return fallback


def _inline(text: str) -> str:
    t = html.escape(text)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


def markdown_to_html(md: str, title: str) -> str:
    """Minimal converter for the plan's own markdown (headings, bullets, tables, rules)."""
    out: list[str] = []
    lines = md.splitlines()
    i = 1 if lines and lines[0].startswith("# ") else 0  # the title line becomes the page header
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append("<table>")
            for n, r in enumerate(rows):
                tag = "th" if n == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in r) + "</tr>")
            out.append("</table>")
            continue
        if ln.startswith("- ") or ln.startswith("  - "):
            out.append("<ul>")
            while i < len(lines) and (lines[i].startswith("- ") or lines[i].startswith("  - ")):
                out.append(f"<li>{_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("</ul>")
            continue
        m = re.match(r"(#{1,3}) (.*)", ln)
        if m:
            out.append(f"<h{len(m.group(1))}>{_inline(m.group(2))}</h{len(m.group(1))}>")
        elif ln.strip() == "---":
            out.append("<hr>")
        elif ln.strip():
            out.append(f"<p>{_inline(ln)}</p>")
        i += 1
    body = "\n".join(out).replace("<table>", "<div class='wrap'><table>").replace("</table>", "</table></div>")
    return brand.page(title, title, "\n" + body + "\n", eyebrow="Performance test plan") + "\n"


def build_test_plan(project_dir: Path, version: str = "v0.1") -> Path:
    brd = _load_yaml(project_dir / "brd.yaml")
    env = _load_yaml(project_dir / "environments.yaml")
    cat = _load_yaml(project_dir / "api-catalogue.yaml")

    meta = brd.get("meta") if isinstance(brd.get("meta"), dict) else {}
    project_name = (
        meta.get("application")
        or brd.get("project", {}).get("name")
        or brd.get("application", {}).get("name")
        or project_dir.name
    )
    active_env = env.get("active") or env.get("active_environment") or env.get("default_environment") or "default"
    envs_map = env.get("environments") if isinstance(env.get("environments"), dict) else {}
    env_cfg = envs_map.get(active_env, env) if isinstance(envs_map, dict) else env

    run_plan = env_cfg.get("run_plan") if isinstance(env_cfg, dict) and isinstance(env_cfg.get("run_plan"), dict) else {}
    load_steps = _fmt_list(run_plan.get("load_steps"), "10 -> 25 -> 50 VUs (Advised baseline)")
    ramp_up = str(run_plan.get("ramp_up", "2m"))
    steady = str(run_plan.get("steady", "5m"))
    ramp_down = str(run_plan.get("ramp_down", "1m"))

    txns = brd.get("transactions") if isinstance(brd.get("transactions"), list) else []
    endpoints = (
        cat.get("apis")
        if isinstance(cat.get("apis"), list)
        else (cat.get("endpoints") if isinstance(cat.get("endpoints"), list) else [])
    )

    txn_rows = []
    for t in txns:
        if isinstance(t, dict):
            tid = t.get("id", "BT")
            name = t.get("name", "Unnamed Journey")
            mix = t.get("traffic_share", t.get("mix_pct", t.get("weight_pct", "TBD")))
            sla = t.get("p95_ms", t.get("sla_p95_ms", "Per NFR/Advised"))
            txn_rows.append(f"| {tid} | {name} | {mix} | {sla} |")
    if not txn_rows:
        txn_rows.append("| BT01 | Primary User Journey (derived from catalogue/intake) | 100% | Advised baseline |")

    ep_rows = []
    for ep in endpoints[:25]:
        if isinstance(ep, dict):
            method = ep.get("method", "GET")
            path = ep.get("path", ep.get("url", "/"))
            tx = ep.get("transaction", ep.get("bt", "Unmapped"))
            rw = ep.get("safe_to_load", ep.get("mode", "read/write"))
            ep_rows.append(f"| {method} | `{path}` | {tx} | {rw} |")
    if not ep_rows:
        ep_rows.append("| - | No endpoints catalogued yet | - | Run catalogue stage first |")

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    content = f"""# Performance Test Plan – {project_name} ({version})

- **Generated:** {now_str}
- **Project Path:** `{project_dir.relative_to(REPO_ROOT) if project_dir.is_relative_to(REPO_ROOT) else project_dir}`
- **Target Environment:** `{active_env}`
- **Target Base URL:** `{env_cfg.get("base_url", env_cfg.get("url", "See environments.yaml"))}`

---

## 1. Purpose, Scope & Guardrails
- **Objective:** {_fmt_list(brd.get("purpose"), "Validate system responsiveness, throughput, stability, and saturation boundaries against business goals and environment constraints.")}
- **In-Scope Journeys:** {_fmt_list(brd.get("scope_in"), "See Section 2.")}
- **Out-of-Scope / Guardrails:** {_fmt_list(brd.get("scope_out"), "Do not execute destructive operations or unapproved third-party charges.")}
- **Environment Constraints:** {_fmt_list(env_cfg.get("test_windows"), "Respect allowed test windows and concurrency caps.")}

---

## 2. Business Transactions & Workload Mix

| ID | Transaction / Journey | Traffic Mix | Target p95 |
|---|---|---|---|
{chr(10).join(txn_rows)}

---

## 3. Test Types & Execution Schedule

| Test Type | Workload / Progression | Ramp Up | Steady | Ramp Down | Purpose |
|---|---|---|---|---|---|
| **Smoke** | 1–5 VUs | 30s | 1m | 30s | Verify script, auth, and endpoint health |
| **Load** | {load_steps} | {ramp_up} | {steady} | {ramp_down} | Validate expected normal/peak traffic |
| **Stress** | Stepped above peak until saturation/errors | {ramp_up} | {steady} | {ramp_down} | Identify bottleneck and breaking point |
| **Spike** | Rapid jump to surge VUs and drop | 15s | 2m | 30s | Test burst handling and recovery |
| **Endurance** | Sustained moderate load | {ramp_up} | 60m+ | {ramp_down} | Detect memory leaks, connection pool exhaustion, or drift |

---

## 4. Endpoint Mapping Summary (from `api-catalogue.yaml`)

| Method | Path / Endpoint | Transaction | Safe to Load |
|---|---|---|---|
{chr(10).join(ep_rows)}

---

## 5. Pass/Fail Criteria & Abort Conditions
- **Target Thresholds:** Confirm p95/p99 latency and error-rate gates in `brd.yaml` / `environments.yaml` before final sign-off.
- **Immediate Abort Triggers:**
  - HTTP `5xx` or failed request rate exceeds **5%** sustained over **2 minutes** (or **>20%** in a single minute).
  - Target system becomes unresponsive or triggers rate-limiting (`429`) / gateway overload (`503`) beyond agreed test ceiling.
  - Environment owner or operations lead requests an immediate stop.

---

## 6. Test Data, Monitoring & Pre-Flight Checklist
- **Test Data:** {_fmt_list(env_cfg.get("test_data"), "Use synthetic or pre-approved non-production data; verify account pool size exceeds peak VUs.")}
- **Telemetry / Monitoring:** Capture load-generator metrics plus available APM, container/host CPU & memory, and database metrics.
- **Pre-Flight Gate:** Confirm `targetcheck` passes, test data is seeded, and monitoring is active before starting load runs.

---

## 7. Test Plan Sign-Off

| Role | Name | Status | Date |
|---|---|---|---|
| Performance Test Lead | | Draft / Ready | |
| Environment / Ops Owner | | Pending Approval | |
| Business / Product Owner | | Pending Approval | |
"""

    out_path = project_dir / "test-plan.md"
    out_path.write_text(content, encoding="utf-8")
    first = content.splitlines()[0].lstrip("# ")
    (project_dir / "test-plan.html").write_text(markdown_to_html(content, first), encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate test-plan.md for a perf-harness project.")
    parser.add_argument("project", help="Project path relative to repo root or projects/ (e.g., projects/PST/Toolshop)")
    parser.add_argument("--version", default="v0.1", help="Test plan version label (default: v0.1)")
    args = parser.parse_args()

    p = Path(args.project)
    if not p.is_absolute():
        candidate = REPO_ROOT / p
        if not candidate.exists() and (REPO_ROOT / "projects" / p).exists():
            candidate = REPO_ROOT / "projects" / p
        p = candidate

    if not p.exists():
        print(f"Error: Project directory not found: {p}", file=sys.stderr)
        return 1

    out = build_test_plan(p, version=args.version)
    print(f"Wrote {out} and {out.with_suffix('.html')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
