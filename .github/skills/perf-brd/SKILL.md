---
name: perf-brd
description: Stage 1 (BRD). Create the project if needed, read client requirement files (BRD, emails, notes, spreadsheets, transcripts) or handle zero-document intake into brd.yaml without inventing anything, ask only for business facts with copy-paste examples, offer advised values for technical parameters, render the BRD, the test plan and the client confirmation Word file, and track open items.
argument-hint: 'client and app, e.g. client PST, app Toolshop'
---

# BRD: intake and builder (stage 1)

Do stage 1 only, then stop. No catalogue, script or runs; nothing here sends a request.

## 1. Project and sources
1. If the client and application name are not given, ask in one message with an example (`client PST, app Toolshop`) and for the environment URL and owner (`URL https://staging.example.com, owner Jane Doe (QA lead)`). Skip anything already given.
2. If `projects/<client>/<app>/` does not exist, create it with a `sources/` folder, copy `templates/brd.template.yaml` to `brd.yaml` and `templates/environments.template.yaml` to `environments.yaml`, and create `STATE.md` with stage "1. Collect requirements". If it exists, keep everything in it.
3. If `sources/` is empty, give the exact folder path and ask "Have you placed the BRD / requirement documents in sources/?" with the example reply `Done, files placed`. If the user has none, continue with the questions only (example `No client documents; proceed with guided questions`; optionally `templates/client-intake.template.md`). That answer clears the `sources` gate; do not stop on it again.
4. Run `python tools/next.py <project folder>`. If it reports a stage after stage 1, say where the project stands and stop.

## 2. Intake
1. Read every file in `sources/` fully (PDF, Word, Markdown, text, CSV, transcript). If one holds secrets (passwords, tokens, API keys, card numbers, real personal data), do not copy them, tell the user which file, and continue without them.
2. Environment facts (URL, owner, authorisation, limits, monitoring, test windows, test data) go into `environments.yaml`, never into `brd.yaml`. Never guess the URL. Credentials are never stored: only environment variable NAMES.
3. Extract stated facts into `brd.yaml`:
   - Copy only what the sources state. Keep the client's wording for vague statements (for example "should be responsive") and add an open item instead of making it measurable.
   - Sections labelled "Proposed", "Initial Assumptions" or "Test Plan / Workload Progression" are recorded as `Assumed` or `Advised` (needing confirmation), not `Stated` client SLAs.
   - Do not derive figures (do not turn 1,200 orders/day into TPS).
   - Every value gets an `evidence` entry: `{field: "workload.peak_concurrent_users", source: "client_brd.pdf p.3"}`.
4. Run `python tools/brd.py check <brd.yaml>`.
5. Ask everything in ONE message, in three parts:
   - **Business facts** from `python tools/brd.py questions <brd.yaml>`, each with its copy-paste example.
   - **Advised values** from `python tools/brd.py advise <brd.yaml>` as a table; say "Reply 'accept' or change any row."
   - The **run plan** (load steps, durations, discovery write actions, build the pack if targets are missed) with a ready-to-accept example, so the rest of the flow does not stop again.
6. Apply the answers:
   - Each stated business fact gets `evidence` source "user answer, <date>". An unknown fact becomes one open item; if it is peak users, re-run `advise`, which then offers the environment limit as the advised peak.
   - On "accept" run `python tools/brd.py advise <brd.yaml> --apply` (`--skip=key,...` for rows the user changed, then write those as user answers).
   - Re-run `check`. If gaps remain only because facts are unknown and the user wants to go on, set `meta.open_items_decision: proceed_with_open_items` with evidence and leave `meta.status: Draft`.
7. Anything the user cannot answer yet goes in `open_items` with an owner if known.

## 3. Build the BRD
1. Run `python tools/envconf.py check <project>` and `python tools/brd.py check <brd.yaml>` and show the results. Section 8 of the BRD is rendered from the active environment; change it in `environments.yaml` (or `python tools/envconf.py use`), not `brd.yaml`.
2. Run `python tools/brd.py render <brd.yaml>`. It writes `brd.md`: 1 Purpose, 2 Objectives and scope, 3 Stakeholders, 4 Business transactions, 5 Workload model, 6 Performance requirements, 7 Test types, 8 Environment and data, 9 Abort conditions, 10 Monitoring and reporting, 11 Assumptions/constraints/dependencies/risks, 12 Acceptance and exit criteria, 13 Open items, 14 Approval. Missing values show as `[NOT PROVIDED]`. Never edit `brd.md` by hand.
3. Write `open-items.md`: one line per missing must-have and per `open_items` entry, with owner and due date if known.
4. Versioning: keep `meta.status` "Draft" and `meta.version` 0.x while must-haves are missing. Set "In review" only when `check` passes and the user confirms. Never set "Approved": only the client's business owner approves.
5. Run `python tools/testplan.py <project>` (writes `test-plan.md` and `test-plan.html`; the skill `perf-test-plan-builder` explains them). Stage 1 is not done without both. Never hand-edit them.
6. Client confirmation: run `python tools/brd.py provenance <brd.yaml>` and show the Stated / Advised / Assumed / Not evidenced / Open counts, then `python tools/brdexport.py <project>`. It writes `client-pack/brd-confirmation-v<version>.docx`. Give the user the path and say it is for the client to review, answer and sign. When the client returns it, record their answers in `brd.yaml` with evidence "client confirmation document, <date>" and ask before changing any status or approval.
7. Update `STATE.md` (stage, date, missing must-haves, open items) and tell the user: here is `brd.md`, here is what is still missing, please review before it goes to the client.

## Do not
- Do not add requirements, targets or sections the sources and answers do not support.
- Do not fill the Approval table or the Word file's sign-off, edit the .docx, or send it.
- Do not produce Word or PDF by retyping; Word comes only from `tools/brdexport.py`.
