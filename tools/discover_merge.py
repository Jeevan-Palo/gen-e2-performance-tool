#!/usr/bin/env python3
"""Generic multi-capture HAR normalizer, merger, and correlation/safety helper."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse, parse_qsl
import yaml

STATIC_EXT_RE = re.compile(
    r"\.(css|js|mjs|map|png|jpg|jpeg|gif|webp|svg|ico|woff|woff2|ttf|eot)(\?.*)?$",
    re.IGNORECASE,
)
ID_SEGMENT_RE = re.compile(
    r"^(\d+|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9A-Z]{26}|[A-Za-z0-9_-]{16,})$"
)
SENSITIVE_KEYS = re.compile(r"pass(word)?|pwd|token|secret|card|cvv|cvc|iban|ssn|api[_-]?key|authorization|cookie", re.I)


def normalize_path(raw_path: str) -> str:
    path_only = raw_path.split("?", 1)[0]
    parts = []
    for seg in path_only.strip("/").split("/"):
        if not seg:
            continue
        parts.append("{id}" if ID_SEGMENT_RE.match(seg) else seg)
    return "/" + "/".join(parts) if parts else "/"


def default_safety(method: str) -> str:
    m = method.upper()
    if m in {"GET", "HEAD", "QUERY"}:
        return "yes"
    return "conditional"


def redact(obj):
    if isinstance(obj, dict):
        return {k: ("<redacted>" if SENSITIVE_KEYS.search(k) else redact(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(x) for x in obj[:3]]
    return obj


def _load_har_entries(path: Path, target_host: str | None = None) -> tuple[list[dict], set[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("log", {}).get("entries", []) if isinstance(data, dict) else []
    out: list[dict] = []
    excluded: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        req = entry.get("request", {})
        resp = entry.get("response", {})
        if not isinstance(req, dict):
            continue
        method = str(req.get("method", "GET")).upper()
        url = str(req.get("url", ""))
        if not url or STATIC_EXT_RE.search(url):
            continue
        u = urlparse(url)
        mime = (resp.get("content") or {}).get("mimeType", "") if isinstance(resp, dict) else ""
        if target_host and u.netloc and u.netloc != target_host:
            if "json" in mime or entry.get("_resourceType") in ("xhr", "fetch"):
                excluded.add(u.netloc)
            continue
        if not ("json" in mime or entry.get("_resourceType") in ("xhr", "fetch") or method in {"POST", "PUT", "PATCH", "DELETE", "QUERY"}):
            continue
        raw_path = (u.path or "/") + (f"?{u.query}" if u.query else "")
        out.append({
            "method": method,
            "raw_path": raw_path,
            "path_only": u.path or "/",
            "query": u.query,
            "status": resp.get("status") if isinstance(resp, dict) else None,
            "mime": mime,
            "latency_ms": round(entry.get("time", 0)),
        })
    return out, excluded


def merge_captures(capture_paths: list[Path], out_yaml: Path, base_url: str = "") -> dict:
    target_host = urlparse(base_url).netloc if base_url else None
    merged: dict[tuple[str, str], dict] = {}
    excluded_hosts: set[str] = set()
    for idx, cap in enumerate(capture_paths, start=1):
        pass_tag = f"pass_{idx}_{cap.stem}"
        items, excl = _load_har_entries(cap, target_host=target_host)
        excluded_hosts |= excl
        for item in items:
            norm = normalize_path(item["path_only"])
            key = (item["method"], norm)
            if key not in merged:
                merged[key] = {
                    "id": f"API-{len(merged) + 1:03d}",
                    "name": f"{item['method']} {norm}",
                    "method": item["method"],
                    "path": norm,
                    "sample_paths": [item["raw_path"]],
                    "seen_in_passes": [pass_tag],
                    "query_params": [{"name": k, "example": v, "required": False} for k, v in parse_qsl(item["query"])][:10],
                    "response": {"status": item["status"], "content_type": item["mime"]},
                    "transaction": "",
                    "safe_to_load": default_safety(item["method"]),
                    "dynamic_values": [],
                    "depends_on": [],
                    "observed_latency_ms": item["latency_ms"],
                    "evidence": {"source_type": "har", "source": cap.name, "confidence": "medium"},
                }
            else:
                rec = merged[key]
                if pass_tag not in rec["seen_in_passes"]:
                    rec["seen_in_passes"].append(pass_tag)
                if item["raw_path"] not in rec["sample_paths"] and len(rec["sample_paths"]) < 5:
                    rec["sample_paths"].append(item["raw_path"])

    doc = {
        "meta": {
            "base_url": base_url,
            "excluded_hosts": sorted(excluded_hosts),
            "capture_count": len(capture_paths),
            "unique_endpoints": len(merged),
        },
        "apis": list(merged.values()),
        "flows": [],
        "notes": [
            "Merged from multiple browser/HAR passes. Assign each API to a BRD transaction, verify dynamic_values/depends_on, and review conditional write calls before running load tests."
        ],
    }
    out_yaml.parent.mkdir(parents=True, exist_ok=True)
    out_yaml.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return doc


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge and normalize multiple HAR captures into a candidate API catalogue.")
    parser.add_argument("captures", nargs="+", help="One or more .har files from happy-path, filter, and mutation passes")
    parser.add_argument("--out", default="discovered-api-catalogue.yaml", help="Output YAML path")
    parser.add_argument("--base-url", default="", help="Optional target base URL to filter same-host API calls")
    args = parser.parse_args()

    paths = [Path(p) for p in args.captures]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        print(f"Missing capture files: {', '.join(missing)}", file=sys.stderr)
        return 1

    doc = merge_captures(paths, Path(args.out), base_url=args.base_url)
    print(f"Merged {doc['meta']['unique_endpoints']} unique endpoints from {len(paths)} capture(s) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
