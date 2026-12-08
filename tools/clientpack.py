#!/usr/bin/env python3
"""Build the client pack: a folder and zip with a cover page, the BRD, every run's report and the evidence.
Usage: python tools/clientpack.py <project_dir> [--run RUN_ID] [--allow-incomplete] [--open]
Output: <project_dir>/client-pack/<app>-<run-id>/ (index.html is the cover) and a .zip next to it. Nothing is sent anywhere.
Refuses to build if the BRD has missing must-have parameters, no passed load run exists, or a secret-like string is found. Requires PyYAML.
"""
import sys, os, re, json, shutil, hashlib, zipfile, argparse, datetime, html, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envconf, brd as brdtool, report as rep, brand
esc = rep.esc
SECRETS = [re.compile(r"Bearer\s+[A-Za-z0-9\-_\.=]{20,}"), re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
           re.compile(r"(?i)(password|passwd|secret|api[_-]?key|token)['\"]?\s*[:=]\s*['\"]?(?!<redacted>|\$\{|\{\{|<|\s)[A-Za-z0-9_\-/+=]{8,}")]
sha256 = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
now = lambda: datetime.datetime.now(datetime.timezone.utc)

def md_to_html(md):
    out, lines, i, ol = [], md.splitlines(), 0, False
    cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
    while i < len(lines):
        l = lines[i]
        if ol and not re.match(r"\d+\. ", l): out.append("</ol>"); ol = False
        if l.startswith("# "): out.append(f"<h1>{esc(l[2:])}</h1>")
        elif l.startswith("## "): out.append(f"<h2>{esc(l[3:])}</h2>")
        elif l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"): rows.append(lines[i]); i += 1
            t = ["<table><tr>" + "".join(f"<th>{esc(c)}</th>" for c in cells(rows[0])) + "</tr>"]
            for r in rows[2:]: t.append("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in cells(r)) + "</tr>")
            out.append("".join(t) + "</table>"); continue
        elif re.match(r"\d+\. ", l):
            if not ol: out.append("<ol>"); ol = True
            out.append("<li>" + esc(re.sub(r"^\d+\. ", "", l)) + "</li>")
        elif l.strip(): out.append(f"<p>{esc(l)}</p>")
        i += 1
    if ol: out.append("</ol>")
    return "\n".join(out)

def page(title, heading, body, sub=""):
    return brand.page(title, heading, body, sub)

def list_runs(d, env_name):
    rd, out = os.path.join(d, "runs"), []
    for r in sorted(os.listdir(rd)) if os.path.isdir(rd) else []:
        f = os.path.join(rd, r, "run.json")
        if os.path.exists(f):
            j = json.load(open(f))
            if j.get("env") == env_name: out.append((r, j))
    return out

def choose(runs, peak, wanted, allow_missed=False):
    if wanted:
        for r, j in runs:
            if r == wanted: return r, j
        sys.exit(f"Run '{wanted}' not found for the active environment.")
    outcomes = ("passed", "thresholds_failed") if allow_missed else ("passed",)  # thresholds_failed only under an approved run plan
    ok = [x for x in runs if x[1].get("profile") == "load" and x[1].get("outcome") in outcomes]
    if not ok: sys.exit("No passed load run exists for the active environment. Run a load test first.")
    peak_ok = [x for x in ok if peak and x[1].get("vus", 0) >= peak]
    pool = peak_ok or ok
    return sorted(pool, key=lambda x: (x[1].get("vus", 0), x[0]))[-1]

VERDICT = {"ok": "PASS", "warn": "INCONCLUSIVE", "bad": "FAIL"}
VPILL = {"ok": "met", "warn": "nm", "bad": "notmet"}

def verdict_card(F, peak):
    """Large PASS / FAIL / INCONCLUSIVE label with a one-line answer on readiness. Wording follows the report's verdict; nothing is added by hand."""
    run, res, v = F["run"], F["res"], F["vcls"]; vus = run.get("vus"); nm = sum(1 for x in res if x["status"] == "Not met")
    below = f", below the agreed peak of {peak} users" if peak and (vus or 0) < peak else ""
    if v == "ok": q = f"Yes. The application met every active requirement at {vus} concurrent users."
    elif v == "warn": q = f"Not yet proven. Every measured value was within its target at {vus} user(s), but no requirement can be judged until a run reaches the agreed peak of {peak} users."
    elif nm: q = f"No. {nm} requirement(s) were not met at {vus} user(s){below}. See 'What failed and why' below."
    else: q = f"No. The run did not complete normally ({rep.outcome_label(run.get('outcome'))[0].lower()}), so the requirements could not be confirmed."
    sub = f"Run outcome: {rep.outcome_label(run.get('outcome'))[0]}." + (f" {F['vsub']}" if v != "bad" else "")
    return (f"<section class='verdict {v}' aria-label='Overall result'><div class='big'>{VERDICT[v]}</div><div><p class='q'>Is the application ready for the agreed load? {esc(q)}</p>"
            f"<p class='muted'>{esc(sub)}</p></div></section>")

def breaking_points(hist):
    """Where targets were first missed and errors first appeared, across all runs ordered by load."""
    if not hist: return []
    runs = sorted(hist, key=lambda x: (x[1].get("vus", 0), x[1].get("start_utc", "")))
    out = []
    first_bad = next((x for x in runs if x[3]["vcls"] == "bad"), None)
    clean = [x[1].get("vus", 0) for x in runs if x[3]["vcls"] != "bad"]
    if first_bad: out.append(f"Targets were first missed at {first_bad[1].get('vus')} user(s) (run started {first_bad[1].get('start_utc')}).")
    out.append(f"Highest load with no target missed: {max(clean)} user(s)." if clean else "No run met every target, including the lowest load tested.")
    err = next((x for x in runs if (rep.req_stats(x[2])[2] or 0) > 0), None)
    if err: out.append(f"Failed requests first appeared at {err[1].get('vus')} user(s) ({(rep.req_stats(err[2])[2] or 0)*100:.2f}% of requests).")
    else: out.append("No request failed in any run.")
    return out

def trend_chart(hist, rows, tx_ids):
    """SVG of p95 per transaction against the number of users, with each p95 target as a dashed line."""
    by = {}
    for r, j, MM, _ in sorted(hist, key=lambda x: x[1].get("start_utc", "")): by[j.get("vus", 0)] = MM   # latest run per user count
    xs = sorted(by)
    if len(xs) < 2: return ""
    pts = {t: [(i, by[u][f"transaction_duration{{transaction:{t}}}"]["p(95)"]) for i, u in enumerate(xs) if "p(95)" in (by[u].get(f"transaction_duration{{transaction:{t}}}") or {})] for t in tx_ids}
    tg = {r["id"]: r["t95"] for r in rows if r.get("t95")}
    vals = [v for p in pts.values() for _, v in p] + list(tg.values())
    if not vals: return ""
    W, L, R, T, B, H = 760, 64, 40, 14, 34, 230
    top = max(vals) * 1.15
    x = lambda i: L + (W - L - R) * (i / (len(xs) - 1)); y = lambda v: T + (H - T - B) * (1 - v / top)
    s = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="p95 response time per transaction as the number of users grows; the table below lists the same values">']
    for g in (0, 0.5, 1): s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(top*g):.1f}" y2="{y(top*g):.1f}" stroke="#d6e6df"/><text x="{L-6}" y="{y(top*g)+4:.1f}" text-anchor="end" class="ax">{rep.ms(top*g)}</text>')
    for i, u in enumerate(xs): s.append(f'<text x="{x(i):.1f}" y="{H-12}" text-anchor="middle" class="ax">{u} user{"s" if u != 1 else ""}</text>')
    for k, t in enumerate(tx_ids):
        c = rep.PAL[k % len(rep.PAL)]
        if t in tg: s.append(f'<line x1="{L}" x2="{W-R}" y1="{y(tg[t]):.1f}" y2="{y(tg[t]):.1f}" stroke="{c}" stroke-width="1.5" stroke-dasharray="5 4"><title>{esc(t)} p95 target {esc(rep.ms(tg[t]))}</title></line>')
        p = pts.get(t) or []
        if p: s.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="{" ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in p)}"/>' + "".join(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4" fill="{c}"><title>{esc(t)}: {esc(rep.ms(v))} at {xs[i]} users</title></circle>' for i, v in p))
    s.append("</svg>")
    s.append("<p class='muted legend'>" + "".join(f'<span class="sw" style="background:{rep.PAL[k % len(rep.PAL)]}"></span>{esc(t)} p95 ' for k, t in enumerate(tx_ids)) + "&nbsp; Dashed line in the same colour: that transaction's p95 target.</p>")
    return "".join(s)

def recommendations(d, F, hist, peak):
    """Fixed rules applied to the measured results. Each line quotes the figure that triggered it and names no cause."""
    M, run, res, brd, mon = F["M"], F["run"], F["res"], F["brd"], F["mon"]; vus = run.get("vus"); out = []
    for row in F["rows"]:
        for k in ("95", "99"):
            t, v = row.get("t" + k), row.get("p" + k)
            if t and v > t:
                sa = rep.slowest_api(d, M, row["id"])
                out.append(f"Speed up {row['id']} {F['tx_names'].get(row['id']) or ''}: its p{k} is {rep.ms(v)} against a target of {rep.ms(t)} at {vus} user(s) ({(v / t - 1) * 100:.0f}% over). "
                           + (f"Start with {sa[0]} {sa[1]}, its slowest call (p95 {rep.ms(sa[2])}), then profile the other calls in this transaction. " if sa else "")
                           + "Re-run the same load step afterwards to confirm the gain.")
                break
    fail = rep.req_stats(M)[2] or 0
    if fail > 0:
        cf = rep.check_fails(json.load(open(os.path.join(F["rdir"], "summary.json"))))
        out.append(f"Find out why {fail*100:.2f}% of requests failed at {vus} user(s)" + (f" (check '{cf[0][0]}' failed {cf[0][1]:,} times)" if cf else "")
                   + f": review the application and server logs for {run.get('start_utc')} to {run.get('end_utc')} UTC.")
    if int((M.get("blocked_responses") or {}).get("count") or 0):
        out.append("Requests were blocked or throttled (429/503): agree a rate-limit exemption or a dedicated test environment with the environment owner before the next run.")
    if run.get("outcome") == "aborted_by_threshold":
        out.append(f"The run at {vus} user(s) was stopped by a safety rule; fix the points above before stepping the load up again.")
    top = max([j.get("vus", 0) for _, j, _, _ in hist if j.get("profile") == "load"] or [0])
    if peak and top < peak:
        out.append(f"Re-test at the agreed peak of {peak} users once the points above are addressed; the highest load tested so far is {top} user(s).")
    if not (mon and mon.get("samples")):
        out.append("Collect server CPU and memory during the next run (monitoring in environments.yaml), so slow responses can be linked to server load.")
    else:
        k6s = rep.generator_stats(mon)
        if (k6s.get("cpu_max_run") or 0) >= 100: out.append(f"The load generator peaked at {k6s['cpu_max_run']:.0f}% CPU; run {rep.tool_name(run)} on a machine with spare cores so it does not distort the timings.")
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
    if F["vcls"] == "ok": out.insert(0, f"No performance action is needed at {vus} users; keep this run as the baseline to compare future releases against.")
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--run"); ap.add_argument("--allow-incomplete", action="store_true"); ap.add_argument("--open", action="store_true")
    a = ap.parse_args(); d = a.project.rstrip("/")
    cfg = envconf.load(d) or {}; active = cfg.get("active")
    raw = yaml.safe_load(open(os.path.join(d, "brd.yaml"), encoding="utf-8")) or {}
    brd = brdtool.apply_env(yaml.safe_load(open(os.path.join(d, "brd.yaml"), encoding="utf-8")) or {}, d)
    missing = brdtool.check(brd)
    if missing and not a.allow_incomplete: sys.exit("The BRD still has missing must-have parameters, so no client pack is built:\n  - " + "\n  - ".join(missing))
    pm = re.search(r"\d[\d,]*", str((brd.get("workload") or {}).get("peak_concurrent_users", ""))); peak = int(pm.group(0).replace(",", "")) if pm else 0
    runs = list_runs(d, active)
    rp = envconf.plan(envconf.get_env(d)[1]); rid, run = choose(runs, peak, a.run, bool(rp and rp["pack_if_targets_missed"]))
    page_main, F = rep.build(d, rid)
    meta, res = F["meta"], F["res"]; app = re.sub(r"[^A-Za-z0-9]+", "-", str(meta.get("application", "app"))).strip("-").lower()[:24].strip("-")
    root = os.path.join(d, "client-pack", f"{app}-{rid}")
    if os.path.exists(root): shutil.rmtree(root)
    if os.path.exists(root + ".zip"): os.remove(root + ".zip")   # a failed build must not leave an older zip behind
    os.makedirs(os.path.join(root, "runs"))
    warns = []
    if str(meta.get("status", "")).lower() != "approved": warns.append(f"BRD status is '{meta.get('status')}': the client will see that status.")
    if not meta.get("prepared_by"): warns.append("meta.prepared_by is empty, so the pack says 'not stated'.")
    # per-run folders (reports rebuilt with the current tool so all are consistent)
    hist, excluded = [], 0
    for r, j in runs:
        src = os.path.join(d, "runs", r)
        if not os.path.exists(os.path.join(src, "summary.json")): excluded += 1; continue
        dst = os.path.join(root, "runs", r); os.makedirs(dst)
        for f in ("run.json", "summary.json", "k6-output.txt", "jmeter-output.txt", "results.jtl", "monitoring.json", "dashboard.html"):
            if os.path.exists(os.path.join(src, f)): shutil.copy(os.path.join(src, f), dst)
        pg, f = rep.build(d, r); open(os.path.join(dst, "report.html"), "w", encoding="utf-8").write(pg)
        M = json.load(open(os.path.join(src, "summary.json")))["metrics"]
        hist.append((r, j, M, f))
    # BRD
    brd_md = brdtool.render(brd); brd_head, _, brd_rest = brd_md.partition("\n")
    brd_html = page("Business requirements document", brd_head[2:] if brd_head.startswith("# ") else "Business requirements document",
                    "<p><a href='index.html'>&larr; Back to the summary</a></p>" + md_to_html(brd_rest if brd_head.startswith("# ") else brd_md),
                    f"{esc(meta.get('application'))} &middot; {esc(meta.get('client'))}")
    open(os.path.join(root, "brd.html"), "w", encoding="utf-8").write(brd_html)
    # cover
    run_, env = F["run"], F["env"]; mon = F["mon"]; M = F["M"]
    fval = lambda k, f="value": (M.get(k) or {}).get(f)
    rq = rep.req_stats(M)
    tx_ids = [r["id"] for r in F["rows"]]
    h = []
    h.append("<div class='meta'>" + "".join(f"<div><b>{esc(k)}</b>{esc(v)}</div>" for k, v in [
        ("Result based on run", rid), ("Test window (UTC)", f"{run_.get('start_utc')} to {run_.get('end_utc')}"), ("Load", f"{run_.get('vus')} concurrent users"),
        ("Environment", f"{run_.get('env')} ({run_.get('env_type')})"), ("BRD", f"v{meta.get('version')} ({meta.get('status')})"),
        ("Prepared by", meta.get("prepared_by") or "not stated"), ("Pack created", now().strftime("%Y-%m-%d %H:%M UTC"))]) + "</div>")
    dur = f"ramp-up {run_.get('ramp_up')}, steady {run_.get('steady')}, ramp-down {run_.get('ramp_down')}"
    h.append(verdict_card(F, peak))
    blocked = int(fval('blocked_responses', 'count') or 0)
    top = max([j.get("vus", 0) for _, j, _, _ in hist if j.get("profile") == "load"] or [0])
    h.append("<h2>At a glance</h2><ul>" + "".join(f"<li>{x}</li>" for x in [
        f"<b>Load tested:</b> {esc(run_.get('vus'))} concurrent users ({esc(dur)}) on the <b>{esc(run_.get('env'))}</b> environment ({esc(run_.get('env_type'))}).",
        f"<b>Agreed peak:</b> {esc(peak or 'not stated')} users; <b>highest load tested:</b> {esc(top)} users.",
        f"<b>Requests:</b> {int(rq[0] or 0):,} {esc(rq[3])} sent; <b>{(rq[2] or 0)*100:.2f}% failed</b>; {blocked} blocked or throttled.",
        "<b>Requirements:</b> " + ", ".join(f"{sum(1 for x in res if x['status'] == s)} {s.lower()}" for s in ("Met", "Not met", "Not measured at peak load", "Not measured", "Deferred") if any(x['status'] == s for x in res)) + ".",
        f"<b>Runs in this pack:</b> {len(hist)} (smoke check and load steps); every figure is read directly from the load tool's output files."]) + "</ul>")
    if F["findings"]:
        h.append("<section class='findings' aria-labelledby='wf'><h3 id='wf'>What failed and why</h3><ul>" + "".join(f"<li>{esc(x)}</li>" for x in F["findings"]) + "</ul><p class='muted'>Facts measured in the selected run. They show where the time or errors occurred; they do not identify the underlying cause, which needs the application team's investigation.</p></section>")
    recs = recommendations(d, F, hist, peak)
    h.append("<h2>Recommendations</h2><ol class='recs'>" + "".join(f"<li>{esc(x)}</li>" for x in recs) + "</ol><p class='muted'>Generated by fixed rules from the measured results; each point quotes the figure that triggered it.</p>")
    h.append("<h2>Requirement results</h2><div class='wrap'><table><tr><th>ID</th><th>Requirement</th><th>Priority</th><th>Result</th><th>Measured</th></tr>")
    cls = {"Met": "met", "Not met": "notmet", "Not measured at peak load": "nm", "Not measured": "nm", "Deferred": "def"}
    for x in res:
        r = x["r"]; req = f"{r.get('transaction')}: {r.get('metric')} {r.get('target')}" + (f" at {r.get('percentile')}" if r.get("percentile") not in (None, "", "n/a") else "") + f" (peak load: {peak or 'n/a'} users)"
        h.append(f"<tr{rep.ROWCLS.get(x['status'], '')}><td>{esc(r['id'])}</td><td>{esc(req)}</td><td>{esc(r.get('priority')) or '&ndash;'}</td><td><span class='pill {cls.get(x['status'],'nm')}'>{esc(x['status'])}</span></td><td>{esc(x['measured']) or '&ndash;'}" + (f"<br><span class='muted'>{esc(x['note'])}</span>" if x['note'] and x['status'] != 'Deferred' else "") + "</td></tr>")
    h.append("</table></div>")
    h.append("<h2>Response times at this load</h2><div class='wrap'><table><tr><th>Transaction</th><th class='n'>Share of traffic</th><th class='n'>Average</th><th class='n'>p95</th><th class='n'>p99</th><th class='n'>Max</th></tr>")
    for row in F["rows"]:
        t = row["id"]; v = M[f"transaction_duration{{transaction:{t}}}"]
        h.append(f"<tr><td>{esc(t)} {esc(F['tx_names'].get(t,''))}</td><td class='n'>{esc(F['share'].get(t,''))}</td>" + "".join(rep.tcell(v, k, row) for k in ("avg", "p(95)", "p(99)", "max")) + "</tr>")
    h.append("</table></div><p class='muted'>Values over their target are marked <span class='over'>&#9650;</span>.</p>")
    h.append("<h2>How the load was stepped up</h2>")
    bp = breaking_points(hist)
    if bp: h.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in bp) + "</ul>")
    h.append(trend_chart(hist, F["rows"], tx_ids))
    h.append("<div class='wrap'><table><tr><th>Run (UTC start)</th><th class='n'>Users</th><th>Profile</th><th>Verdict</th><th>Outcome</th><th class='n'>Requests</th><th class='n'>Failed</th>" + "".join(f"<th class='n'>{esc(t)} p95</th>" for t in tx_ids) + "<th>Report</th></tr>")
    for r, j, MM, ff in sorted(hist, key=lambda x: x[1].get("start_utc", "")):
        ol, oc = rep.outcome_label(j.get("outcome")); vw = VERDICT[ff["vcls"]]; rws = {x["id"]: x for x in ff["rows"]}
        h.append(f"<tr{rep.ROWCLS['Not met'] if ff['vcls'] == 'bad' else ''}><td>{esc(j.get('start_utc'))}</td><td class='n'>{esc(j.get('vus'))}</td><td>{esc(j.get('profile'))}</td><td><span class='pill {VPILL[ff['vcls']]}'>{vw}</span></td><td><span class='pill {oc}'>{esc(ol)}</span></td><td class='n'>{int(rep.req_stats(MM)[0] or 0):,}</td><td class='n'>{(rep.req_stats(MM)[2] or 0)*100:.2f}%</td>"
                 + "".join(rep.tcell(MM[f'transaction_duration{{transaction:{t}}}'], "p(95)", rws.get(t, {})) if f'transaction_duration{{transaction:{t}}}' in MM else "<td class='n'>&ndash;</td>" for t in tx_ids) + f"<td><a href='runs/{esc(r)}/report.html'>open report for {esc(j.get('vus'))} user{'' if j.get('vus') == 1 else 's'}</a></td></tr>")
    h.append("</table></div>" + (f"<p class='muted'>{excluded} run(s) that failed before producing results are not listed.</p>" if excluded else ""))
    if mon and mon.get("samples"):
        h.append("<h2>Server resources during the selected run</h2><p class='muted'>CPU % follows Docker: 100% = one full core. Averages cover the steady phase.</p><table><tr><th>Component</th><th class='n'>CPU avg</th><th class='n'>CPU p95</th><th class='n'>CPU max</th><th class='n'>Memory avg</th><th class='n'>Memory max</th></tr>")
        for n, v in sorted((mon.get("summary") or {}).items(), key=lambda kv: (rep.is_generator(kv[0]), kv[0])):
            f1 = lambda x, u: f"{x:,.1f} {u}" if x is not None else "&ndash;"
            h.append(f"<tr><td>{esc(n)}</td><td class='n'>{f1(v.get('cpu_avg'),'%')}</td><td class='n'>{f1(v.get('cpu_p95'),'%')}</td><td class='n'>{f1(v.get('cpu_max_run'),'%')}</td><td class='n'>{f1(v.get('mem_avg_mib'),'MiB')}</td><td class='n'>{f1(v.get('mem_max_mib'),'MiB')}</td></tr>")
        h.append("</table>")
    h.append("<h2>What this result does and does not show</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in F["lim"]) + "</ul>")
    so = F["brd"].get("scope_out") or []
    if so: h.append("<h2>Not covered in this phase</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in so) + "</ul>")
    oi = [o for o in (F["brd"].get("open_items") or []) if str(o.get("status", "")).lower() == "open" and o.get("question")]
    if oi: h.append("<h2>Open items</h2><ul>" + "".join(f"<li>{esc(o['question'])}</li>" for o in oi) + "</ul>")
    h.append("<h2>Documents in this pack</h2><ul><li><a href='brd.html'>Business requirements document</a> (what was agreed to be tested)</li>" + f"<li><a href='runs/{esc(rid)}/report.html'>Full execution report of the selected run</a>" + ("" if not F['dash'] else f" and its <a href='runs/{esc(rid)}/dashboard.html'>detailed charts</a>") + "</li><li>The report of every other run and the raw evidence files are in the <code>runs/</code> folder.</li><li><code>manifest.json</code> lists every file with a fingerprint (SHA-256).</li></ul>")
    ap_rows = F["brd"].get("approvals") or []
    h.append("<h2>Sign-off</h2><table><tr><th>Role</th><th>Name</th><th>Decision</th><th>Date</th></tr>" + "".join(f"<tr><td>{esc(x.get('role'))}</td><td>{esc(x.get('name')) or '&nbsp;'}</td><td>{esc(x.get('decision')) or '&nbsp;'}</td><td>{esc(x.get('date')) or '&nbsp;'}</td></tr>" for x in ap_rows) + "</table>")
    open(os.path.join(root, "index.html"), "w", encoding="utf-8").write(page(f"Performance test results - {meta.get('application')}", "Performance test results", "".join(h), f"{esc(meta.get('application'))} &middot; {esc(meta.get('client'))}"))
    # secret scan over everything text
    hits = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            if f.endswith((".html", ".json", ".txt", ".jtl")):
                t = open(p, encoding="utf-8", errors="replace").read()
                pats = SECRETS[:2] if f == "dashboard.html" else SECRETS   # k6's own page contains minified code with words like 'token'; only strict token patterns apply to it
                if any(rx.search(t) for rx in pats): hits.append(os.path.relpath(p, root))
    if hits:
        shutil.rmtree(root); sys.exit("Secret-like text found, so no pack was built. Check these files in the runs: " + ", ".join(hits))
    # manifest + zip
    files = sorted(os.path.relpath(os.path.join(dp, f), root) for dp, _, fs in os.walk(root) for f in fs)
    man = {"created_utc": now().strftime("%Y-%m-%dT%H:%M:%SZ"), "application": meta.get("application"), "client": meta.get("client"), "selected_run": rid,
           "brd_version": meta.get("version"), "brd_status": meta.get("status"), "environment": run_.get("env"), "tool": run_.get("tool_version") or run_.get("k6_version"),
           "runs_included": [r for r, _, _, _ in hist], "runs_excluded_no_results": excluded, "files": [{"path": f, "sha256": sha256(os.path.join(root, f))} for f in files if f != "manifest.json"]}
    json.dump(man, open(os.path.join(root, "manifest.json"), "w"), indent=1)
    zp = root + ".zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(root):
            for f in fs: z.write(os.path.join(dp, f), os.path.relpath(os.path.join(dp, f), os.path.dirname(root)))
    for w in warns: print("WARNING:", w)
    print(f"CLIENT PACK: {root}/index.html\nZIP: {zp}\nSelected run: {rid} ({run_.get('vus')} users). Runs included: {len(hist)}. Nothing was sent anywhere.")
    if a.open:
        import webbrowser; webbrowser.open("file://" + os.path.abspath(os.path.join(root, "index.html")))

if __name__ == "__main__": main()
