---
name: perf-client-dashboard
description: Show a business (client) dashboard of a performance-testing project - verdict, requirement results, load progression, breaking points, recommendations, risks, open items and sign-off status - as a live canvas or JSON. Read-only. Use when the user asks for a dashboard, an executive or client summary view, or "where does project X stand" for a business audience.
---

# Client dashboard

A read-only view of one project for business readers: client, product owner, delivery manager. It shows the same verdict, requirement results, breaking points and recommendations as the execution report (`tools/report.py`) and the client pack cover (`tools/clientpack.py`), because it calls those tools' own functions through `tools/dashboard.py`. It writes nothing in the project, sends no request, and does not replace the signed report or the pack.

Usable at any stage: before a load run it shows delivery progress, open items and risks; after runs it adds the verdict and results.

## Procedure
1. Pick the project. If the user did not name one, run `python tools/dashboard.py --list` and ask, with a copy-paste example such as `projects/test/practicesoftwaretesting`.
2. Show it:
   - **Canvas (preferred in a Copilot host):** open the canvas `perf-harness-client-dashboard` (extension in `.github/extensions/perf-client-dashboard/`) with input `{"project": "projects/<client>/<app>"}`. Reuse the same `instanceId` (for example `perf-client-dashboard`) to bring back the same panel. Actions: `show_project` `{"project": "..."}` switches project, `refresh` re-reads the files after a new run, report or pack, and `list_projects` lists the projects.
   - **No canvas available:** run `python tools/dashboard.py projects/<client>/<app>` and summarise its JSON.
3. Tell the user in plain words, using only the dashboard's values:
   - the verdict (PASS, FAIL, INCONCLUSIVE or no result yet), the run it is based on, and users tested against the agreed peak;
   - each requirement result and its measured value;
   - where the system started to struggle (`breaking_points`) and the recommended next actions (`recommendations`);
   - open items, unsigned approvals and the next delivery step.
4. After a new run, report or pack, call `refresh` (or re-run the tool) instead of repeating old figures.

## Do not
- Do not edit `tools/dashboard.py` output, run files, `report.html` or the client pack to change what the dashboard shows. Fix the input (`brd.yaml`, `environments.yaml`, the requirement map) and regenerate through the owning tool, as in `.github/skills/perf-report-builder/SKILL.md`.
- Do not add causes, conclusions or recommendations of your own. Do not call a run below the agreed peak a pass; the dashboard keeps the report's "Not measured at peak load" wording.
- Do not present the dashboard as approval or sign-off, change the BRD status, or share, upload or email anything (rule 14).
- Do not copy credentials, tokens or personal data into a message about the dashboard.
