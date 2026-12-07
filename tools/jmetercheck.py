#!/usr/bin/env python3
"""Check a generated JMeter test plan against the BRD and the API catalogue (the JMeter counterpart of tools/k6check.py).
Usage: python tools/jmetercheck.py <project_dir>
Expects in <project_dir>: brd.yaml, api-catalogue.yaml, jmeter/test-plan.jmx, jmeter/requirement-map.yaml
requirement-map.yaml:
  requirements: [{requirement: PR-01, metric: "transaction_duration{transaction:T2}", threshold: "p(95)<2000"}, ...]   (one requirement may appear several times)
  abort: [{metric: http_req_failed, threshold: "rate<0.02", delay: 1m}, {metric: "transaction_duration{transaction:T2}", threshold: "p(95)<6000", delay: 2m}]
Metric names are the ones tools/runjmeter.py derives from results.jtl: transaction_duration{transaction:Tx} (the Transaction Controller named Tx),
http_req_duration{api:API-nnn} (the HTTP Request named API-nnn), transaction_duration, http_req_duration and http_req_failed (all requests).
Reads the XML only: needs no JMeter and sends no request. Requires PyYAML.
"""
import sys, os, re, xml.etree.ElementTree as ET, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k6check import SECRETS, expected

SCRIPT, MAP = os.path.join("jmeter", "test-plan.jmx"), os.path.join("jmeter", "requirement-map.yaml")
METRIC = re.compile(r"transaction_duration\{transaction:([\w\-]+)\}|http_req_duration\{api:([\w\-]+)\}|transaction_duration|http_req_duration|http_req_failed")
THRESHOLD = re.compile(r"(p\(\d+(?:\.\d+)?\)|rate|count|avg|med|max|min)(<=|<)([\d.]+)")
DELAY = re.compile(r"\d+(s|m)")
LISTENERS = ("ResultCollector", "BackendListener", "Summariser")

def read_map(d):
    """(requirements, abort) from jmeter/requirement-map.yaml; each entry also gets k6_metric, the key tools/report.py reads."""
    p = os.path.join(d, MAP)
    m = (yaml.safe_load(open(p, encoding="utf-8")) or {}) if os.path.exists(p) else {}
    if not isinstance(m, dict): m = {}
    norm = lambda xs: [{**x, "k6_metric": x.get("metric")} for x in (xs or []) if isinstance(x, dict)]
    return norm(m.get("requirements")), norm(m.get("abort"))

def enabled_tree(root):
    """[(element, ancestors)] for every enabled test element; disabled elements and everything under them are skipped."""
    out = []
    def walk(ht, anc):
        kids = list(ht)
        for i, el in enumerate(kids):
            if el.tag == "hashTree": continue
            if el.get("enabled") == "false": continue
            out.append((el, anc))
            nxt = kids[i + 1] if i + 1 < len(kids) else None
            if nxt is not None and nxt.tag == "hashTree": walk(nxt, anc + [el])
    top = root.find("hashTree")
    if top is not None: walk(top, [])
    return out

def structure_problems(root):
    """JMeter needs every test element in a hashTree to be followed by its own hashTree."""
    P = []
    def walk(ht):
        kids = list(ht)
        for i, el in enumerate(kids):
            if el.tag == "hashTree": walk(el); continue
            if i + 1 >= len(kids) or kids[i + 1].tag != "hashTree": P.append(f"{el.tag} '{el.get('testname')}' is not followed by its <hashTree/>; JMeter cannot load the plan")
    top = root.find("hashTree")
    if top is None: P.append("No top-level <hashTree> in the test plan")
    else: walk(top)
    return P

def prop(el, name):
    for p in el.iter():
        if p.get("name") == name: return (p.text or "").strip()
    return None

def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    d = sys.argv[1].rstrip("/"); P, W = [], []
    paths = {"brd": os.path.join(d, "brd.yaml"), "cat": os.path.join(d, "api-catalogue.yaml"), "script": os.path.join(d, SCRIPT), "map": os.path.join(d, MAP)}
    for p in paths.values():
        if not os.path.exists(p): P.append(f"Missing file: {p}")
    if P: print(f"ISSUES to fix ({len(P)}):"); [print(f"  {i}. {x}") for i, x in enumerate(P, 1)]; sys.exit(1)
    brd = yaml.safe_load(open(paths["brd"], encoding="utf-8")) or {}
    cat = yaml.safe_load(open(paths["cat"], encoding="utf-8")) or {}
    raw = open(paths["script"], encoding="utf-8").read()
    try: root = ET.fromstring(raw)
    except ET.ParseError as e: print(f"ISSUES to fix (1):\n  1. test-plan.jmx is not valid XML: {e}"); sys.exit(1)
    if root.tag != "jmeterTestPlan": P.append("test-plan.jmx is not a JMeter test plan (root element must be jmeterTestPlan)")
    P += structure_problems(root)
    els = enabled_tree(root)
    values = [(el, p.get("name"), (p.text or "")) for el, _ in els for p in el.iter() if p.tag.endswith("Prop") and p.text]
    code = "\n".join(v for _, _, v in values)

    if "__P(BASE_URL" not in code: P.append("Test plan must read the target from the BASE_URL property: ${__P(BASE_URL)}")
    for el, name, v in values:
        if re.search(r"https?://", v): P.append(f"Literal URL in {el.tag} '{el.get('testname')}' ({name}); use ${{BASE_URL}}"); break
    for rx in SECRETS:
        if rx.search(code): P.append("Test plan appears to contain a secret or credential; read it from a property (-J) set from an environment variable")
    if "__P(PROFILE" not in code: P.append("No smoke/load PROFILE switch (${__P(PROFILE,smoke)}); a smoke run must be possible before a load run")
    if not re.search(r"__P\(VUS\b|props\.get\(['\"]VUS['\"]\)", code): P.append("No VUS property: the number of users must come from tools/runjmeter.py (${__P(VUS,1)} or props.get('VUS'))")
    if "Math.min(" not in code: P.append("No MAX_VUS cap: compute MAX_VUS with Math.min(<cap from BRD abort conditions>, VUS) so the environment can only lower it")
    tgs = [el for el, _ in els if el.tag == "ThreadGroup"]
    if not tgs: P.append("No Thread Group for the users")
    for tg in tgs:
        if not re.search(r"\$\{", prop(tg, "ThreadGroup.num_threads") or ""): P.append(f"Thread Group '{tg.get('testname')}': the number of threads must be ${{MAX_VUS}}, not a fixed number")
        if prop(tg, "ThreadGroup.scheduler") != "true" or not re.search(r"\$\{", prop(tg, "ThreadGroup.duration") or ""): P.append(f"Thread Group '{tg.get('testname')}': enable the scheduler with duration ${{DURATION}}, so the run length comes from runjmeter.py")
    if any("ThreadGroup" in el.tag and el.tag not in ("ThreadGroup", "SetupThreadGroup", "PostThreadGroup") for el, _ in els): P.append("A plugin thread group is used; runjmeter.py controls only the standard Thread Group (threads, ramp-up, duration)")
    for el, _ in els:
        if el.tag in LISTENERS: P.append(f"Remove the listener '{el.get('testname')}' ({el.tag}): tools/runjmeter.py records results.jtl itself, and listeners can save response bodies")
    if not any(el.tag == "ResponseAssertion" for el, _ in els): P.append("No Response Assertion on the status code: failed responses would not be counted (add 'status is 2xx' at Thread Group level)")

    txc = {}
    for el, _ in els:
        if el.tag == "TransactionController": txc[el.get("testname")] = el
    samplers = [(el, anc) for el, anc in els if el.tag == "HTTPSamplerProxy"]
    by_name = {}
    for el, anc in samplers: by_name.setdefault(el.get("testname"), []).append((el, anc))
    for el, _ in samplers:
        dom = prop(el, "HTTPSampler.domain") or ""; path = prop(el, "HTTPSampler.path") or ""
        if dom: P.append(f"HTTP Request '{el.get('testname')}' has a Server Name '{dom}'; leave it empty and start the path with ${{BASE_URL}}")
        elif not path.startswith("${BASE_URL}"): P.append(f"HTTP Request '{el.get('testname')}': the path must start with ${{BASE_URL}}")
    active_tx = {t.get("id") for t in (brd.get("transactions") or []) if t.get("id")}
    apis = {a.get("id"): a for a in (cat.get("apis") or [])}
    ids = {i for i, a in apis.items() if a.get("transaction") in active_tx and a.get("safe_to_load") not in ("no", "conditional")}
    for f in (cat.get("flows") or []):
        if f.get("transaction") in active_tx:
            for s in (f.get("steps") or []) + (f.get("parallel") or []):
                if s in apis and apis[s].get("safe_to_load") not in ("no", "conditional"): ids.add(s)
    for t in sorted(active_tx):
        c = txc.get(t)
        if c is None: P.append(f"Transaction {t} has no Transaction Controller named '{t}'"); continue
        if prop(c, "TransactionController.parent") == "true": P.append(f"Transaction Controller {t}: untick 'Generate parent sample' (runjmeter.py reads the API rows and the transaction row separately)")
        if prop(c, "TransactionController.includeTimers") == "true": P.append(f"Transaction Controller {t}: untick 'Include duration of timer'; think time must not count as response time")
    for i in sorted(ids):
        if i not in by_name: P.append(f"Catalogue API {i} is not called in the test plan (no HTTP Request named '{i}')"); continue
        want = apis[i].get("transaction")
        for el, anc in by_name[i]:
            in_tx = [x.get("testname") for x in anc if x.tag == "TransactionController"]
            if want not in in_tx: P.append(f"HTTP Request {i} must sit inside the Transaction Controller '{want}'")
            m = (prop(el, "HTTPSampler.method") or "").upper()
            if apis[i].get("method") and m != str(apis[i]["method"]).upper(): P.append(f"HTTP Request {i} uses {m} but the catalogue says {apis[i]['method']}")
    for i, a in apis.items():
        if a.get("transaction") in active_tx and a.get("safe_to_load") in ("no", "conditional") and i in by_name:
            P.append(f"{i} is safe_to_load={a.get('safe_to_load')} but the test plan calls it")
    for name in by_name:
        if name not in apis and not str(name).lower().startswith("setup"):
            P.append(f"HTTP Request '{name}' is not named after a catalogue API id (untimed setUp calls must start with 'setup')")
    for el, _ in els:
        if el.tag == "CSVDataSet":
            fn = prop(el, "filename") or ""; m = re.search(r"data/[^/\\]+$", fn)
            if not m: P.append(f"CSV Data Set '{el.get('testname')}' must read a file in the project's data/ folder (../data/<file>.csv, relative to the .jmx)")
            elif not os.path.exists(os.path.join(d, m.group(0))): P.append(f"CSV Data Set '{el.get('testname')}': {m.group(0)} does not exist (run python tools/testdata.py {d})")

    reqs_map, abort = read_map(d)
    def metric_ok(where, m):
        mm = METRIC.fullmatch(str(m or ""))
        if not mm: P.append(f"{where}: metric '{m}' is not one runjmeter.py produces"); return
        if mm.group(1) and mm.group(1) not in txc: P.append(f"{where}: metric '{m}' names transaction {mm.group(1)}, which has no Transaction Controller")
        if mm.group(2) and mm.group(2) not in by_name: P.append(f"{where}: metric '{m}' names API {mm.group(2)}, which has no HTTP Request")
    reqs = [r for r in (brd.get("requirements") or []) if r.get("id") and r.get("metric") and "deferred" not in str(r.get("notes", "")).lower()]
    mapped = {}
    for m in reqs_map: mapped.setdefault(m.get("requirement"), []).append(m)
    for r in reqs:
        entries = mapped.get(r["id"])
        if not entries: P.append(f"Requirement {r['id']} has no entry under requirements: in {MAP}"); continue
        exp = expected(r)
        if exp is None: W.append(f"{r['id']}: target not machine-checked ({r.get('metric')} {r.get('target')} {r.get('percentile')})")
        for m in entries:
            thr = str(m.get("threshold", "")).replace(" ", "")
            metric_ok(r["id"], m.get("metric"))
            if not THRESHOLD.fullmatch(thr): P.append(f"{r['id']}: threshold '{m.get('threshold')}' must look like p(95)<2000 or rate<0.01")
            elif exp is not None and not exp.match(thr): P.append(f"{r['id']}: BRD says {r.get('target')} {r.get('percentile')} but map threshold is '{m.get('threshold')}'")
    for k in mapped:
        if k not in {r["id"] for r in reqs}: W.append(f"requirement-map has {k}, which is not an active BRD requirement")
    if not abort: P.append(f"No abort: rules in {MAP}: abort conditions from the BRD are not implemented")
    for i, m in enumerate(abort, 1):
        metric_ok(f"abort rule {i}", m.get("metric"))
        if not THRESHOLD.fullmatch(str(m.get("threshold", "")).replace(" ", "")): P.append(f"abort rule {i}: threshold '{m.get('threshold')}' must look like p(95)<6000 or rate<0.02")
        if m.get("delay") not in (None, "", 0) and not DELAY.fullmatch(str(m.get("delay"))): P.append(f"abort rule {i}: delay '{m.get('delay')}' must look like 1m or 30s")
    if abort and not any(m.get("metric") == "http_req_failed" for m in abort): P.append("No abort rule on http_req_failed (error rate)")
    if abort and not any(str(m.get("metric", "")).startswith("transaction_duration") for m in abort): P.append("No abort rule on response time (transaction_duration)")

    if P: print(f"ISSUES to fix ({len(P)}):"); [print(f"  {i}. {x}") for i, x in enumerate(P, 1)]
    if W: print(f"Warnings ({len(W)}):"); [print(f"  - {x}") for x in W]
    if not P: print("OK: JMeter test plan matches the BRD and catalogue.")
    sys.exit(1 if P else 0)

if __name__ == "__main__": main()
