---
name: perf-requirements-intake
description: Read client requirement files (BRD, emails, notes, spreadsheets, transcripts) or handle zero-document intake into brd.yaml without inventing anything. Ask only for business facts with concrete examples and offer advised values for technical parameters.
---

# Requirements intake (stage 1)

## Inputs
Check `projects/<client>/<app>/sources/`.
- **If files exist:** Read every file fully (PDF, Word, Markdown, text, CSV, transcript).
- **If `sources/` is empty:** Do not block. Ask whether the client has any files to drop into `sources/` (or optionally fill `templates/client-intake.template.md`) or if we are starting with zero documents (copy-paste example: `No client documents; proceed with guided questions`). If starting with zero documents, initialize from `templates/brd.template.yaml` and go straight to the business questions + advised defaults below.

## Procedure
1. Check for secrets (passwords, tokens, API keys, card numbers, real personal data). If found: do not copy them anywhere, tell the user which file, and continue without them.
2. Environment facts (URL, owner, authorisation, limits, monitoring, test windows, test data) go into `environments.yaml` (one block per environment), never into `brd.yaml`. Ask the user for the environment URL; never guess it. Credentials are never stored: list only environment variable NAMES.
3. Extract stated facts into `brd.yaml` (structure in `templates/brd.template.yaml`):
   - Copy only what the sources state. Keep the client's wording for vague statements (e.g. "should be responsive") and do not make it measurable yourself; add an open item instead.
   - **Draft / Proposed Sections:** If a source document contains sections labeled "Proposed", "Initial Assumptions", or "Test Plan / Workload Progression", record them as `Assumed` or `Advised` (requiring confirmation) rather than `Stated` client SLAs.
   - Do not convert or derive figures (e.g. do not turn 1,200 orders/day into TPS).
   - For each value, add an entry to `evidence`: `{field: "workload.peak_concurrent_users", source: "client_brd.pdf p.3"}`.
4. Run `python tools/brd.py check projects/<client>/<app>/brd.yaml`.
5. Ask everything in ONE message, in two parts:
   - **Business facts** from `python tools/brd.py questions <brd.yaml>`: plain-English questions for things only the client knows (purpose, scope, journeys, peak users, environment owner), each paired with a concrete copy-paste example.
   - **Advised values** from `python tools/brd.py advise <brd.yaml>`: technical parameters clients rarely know (think time, traffic mix, measurement points, targets, test types, abort limits, test windows, test data). Show them as a table and say: "Reply 'accept' or change any row."
   - In the same message ask for the run plan so the rest of the flow does not stop again.
6. When the user answers:
   - Write each stated business fact with `evidence` source "user answer, <date>". If a fact is unknown, add one open item for it; if it is peak users, re-run `advise`, which then offers the environment limit as the advised peak.
   - On "accept" run `python tools/brd.py advise <brd.yaml> --apply` (use `--skip=key,...` for rows the user changed, then write those values as user answers).
   - Re-run `check`. If gaps remain only because facts are unknown and the user wants to go on, set `meta.open_items_decision: proceed_with_open_items` with evidence and leave `meta.status: Draft`.
7. Anything the user cannot answer yet goes in `open_items` with an owner if known.

## Output
Updated `brd.yaml` and a short summary: what was found, what is missing, what is open. Then continue with `perf-brd-builder`.
