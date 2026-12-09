---
name: perf-api-catalogue
description: Stage 3 (API catalogue). Ask which source to build api-catalogue.yaml from (Postman collection, OpenAPI/Swagger, API list document, HAR recording or browser discovery), import it with tools/catalogue.py, map each API to the BRD transactions and pass the catalogue check. Never sends a request.
argument-hint: 'project folder, e.g. projects/PST/toolshop'
---

# API catalogue (stage 3)

Output: `projects/<client>/<app>/api-catalogue.yaml` (structure in `templates/api-catalogue.template.yaml`). Importing files only reads them: never send a request, never run a collection, never hand-parse Postman, OpenAPI or HAR files.

## 1. Choose the source
One source per run; run this skill again if browser discovery is needed later for gaps.
1. Read `brd.yaml` and `STATE.md`. Stop if `python tools/brd.py check <brd.yaml>` still reports missing must-haves.
2. List `sources/` and propose the likely source by content: JSON with `info.schema` containing `getpostman.com` is a Postman collection (a JSON with a `values` list is its environment file); `openapi` or `swagger` is OpenAPI; `.har` is a HAR recording; Word, PDF, Excel or text listing endpoints is an API list document; nothing usable means ask.
3. Ask the user to choose (mark the detected one as default, with a copy-paste example such as `Postman collection`): Postman collection, OpenAPI / Swagger, API list document, HAR recording, Browser discovery. Never pick for the user when `sources/` holds several kinds.
4. Record the chosen source in `STATE.md` (one line).
5. HAR recording or browser discovery: follow `.github/skills/perf-api-discovery-browser/SKILL.md` instead of the rest of this skill (the only path that may browse, and only under its own rules).

## 2. Import
If `api-catalogue.yaml` does not exist, copy the template. Read `brd.yaml` for the transaction ids (T1, T2, ...).

- **Postman collection** (and optional environment export): `python tools/catalogue.py import-postman <catalogue> <collection.json> [environment.json]`. It takes only what the collection literally states:
  - Method, path, query, headers (secret-looking ones dropped), body (sensitive values `<redacted>`), folder as `business_flow`.
  - From each request's test script: `response.status` (first expected status; all in `expected_statuses`), `content_type`, top-level `fields`, and the response-time limit as a note. These are expected, not observed: the note says so and `confidence` stays `medium`.
  - Variables set by a test script (`pm.environment.set('token', ...)`) and used as `{{token}}` by another request become `dynamic_values` and `depends_on`. A variable nothing sets becomes a note: ask the user where it comes from.
  - From the environment file: variable names and a non-secret `base_url`. Values of secret-looking variables are never read.
  - Requests whose script expects only 4xx (negative tests) go in after the positive ones. One on an already imported route is listed under `notes`; one on a new route is imported with `negative_test: true` and must not go into a load flow.
- **OpenAPI / Swagger**: `python tools/catalogue.py import-openapi <catalogue> <file> [base_url]`.
- **API list in a Word/PDF/Excel/text document**: read it and add entries by hand with `evidence.source_type: document`, the file and page as `source`, and `confidence: medium` or `low`.

## 3. Complete and check
1. Fill what the import cannot know, using only sources or the user's answers: `meta.application` and `meta.base_url` if empty; `transaction` and `step_order` for every API (ask if unclear); `dynamic_values` and `depends_on`; `flows` (ordered API ids per BRD transaction); `safe_to_load`, `side_effects`, `test_data`. Calls that create data, send email, take payment or call third parties must not be `yes` without evidence: mark them `conditional` or `no` and tell the user.
2. Never write tokens, passwords, cookies, API keys or real personal data. Use `<redacted>` or `${ENV_VAR}` names.
3. Run `python tools/catalogue.py check <catalogue> <brd.yaml>`. Fix what the sources allow; ask the user for the rest, at most 5 questions per message, most blocking first, each with a copy-paste example such as `login -> transaction T1, step 1, safe_to_load: false`. Repeat until it reports OK or the user says to proceed.
4. Update `STATE.md` (stage, date, open issues). Do not write any script yet.

## Do not
- Do not invent endpoints, fields or example values that are not in a source.
- Do not drop an API because it looks unimportant; map it or list it under `notes`.
- Do not treat the Postman response-time limit as a BRD requirement or the expected status as confirmed.
- Do not change a `safe_to_load` or `side_effects` value because a request looks harmless.
