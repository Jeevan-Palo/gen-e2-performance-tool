---
name: perf-api-discovery-browser
description: Discover APIs by using the application in a browser across primary, filter/parameter, and mutation passes when no API documentation exists or it is incomplete, and record pages, requests, responses and business flow into api-catalogue.yaml. Use for stage 3 (catalogue) of the performance flow.
---

# API discovery in the browser (stage 3)

Use only on an environment the user has confirmed we may use. Check `environments.yaml` first: browse only the active environment, and only if its `authorisation` is not `not_confirmed`. Never change that value yourself.

## Safety rules (always)
1. Read-only by default: browse, search, open pages and product views. Do NOT submit forms that create or change data (register, create, submit, pay, post, delete) unless the user explicitly approves that exact action in this chat, or the action is listed in the active environment's approved `run_plan.discovery_actions` (then do it once, with synthetic data only).
2. Never use real credentials or real personal data. Use only test accounts the user gives you, and never write them into any file.
3. If the active environment's authorisation is `not_confirmed`, do not browse it at all; tell the user. Otherwise keep discovery to the pages needed, with no scripted or repeated requests and no load of any kind.
4. Stop and tell the user if you see rate limiting, a block page, a CAPTCHA, or any 429/503.
5. Write calls you did not execute (e.g. a payment or order submission) are NOT discovered. Add them from documentation if available, or record them as an open item. Do not invent them.

## Multi-Pass Capture Strategy (App-Agnostic)
A single happy-path click-through often misses secondary branches (filters, sorting, variant/size selection, quantity changes, back navigation, or cancellations). Capture short, targeted passes:
- **Pass 1 (Primary journey):** The main end-to-end flow from `brd.yaml`.
- **Pass 2 (Filters & parameters):** Search, sort, pagination, dropdowns, and detail views.
- **Pass 3 (Mutations & reversals — only when approved):** Edit/quantity updates, back-navigation adjustments, or cancellations using synthetic test data.

## Procedure
1. Pick the BRD transactions to discover (T1, T2, ...) and the start URL from the user.
2. Preferred method, if a browser tool is available (the repo ships an optional Playwright MCP server in `.vscode/mcp.json`; it needs Node.js and the user must start it): open each page of the flow, watch network requests of type XHR/fetch, and note per request: method, URL, request body, response status, response fields, page, and what the user was doing. The safety rules above apply to MCP browsing exactly as to any other browsing.
3. Fallback, always works: ask the user to record one or more HAR files (Chrome: open DevTools > Network, tick "Preserve log", perform each pass, then "Save all as HAR with content") and put them in `sources/`.
   - Single HAR import: `python tools/catalogue.py import-har <catalogue> <file.har> <base_url>`
   - Multi-pass HAR merge & normalize: `python tools/discover_merge.py <pass1.har> <pass2.har> --base-url <base_url> --out <project>/discovered-api-catalogue.yaml` (then merge reviewed endpoints into `api-catalogue.yaml`).
4. For every discovered API fill `transaction`, `step_order`, `page`, `business_flow`, `dynamic_values`, `depends_on`, `safe_to_load` and `side_effects`, only from what you observed. Set `evidence.source_type` to `browser` or `har`.
5. Run `python tools/catalogue.py check <catalogue> <brd.yaml>` and fix or ask, as in the `perf-api-catalogue-from-sources` skill.
6. Update `STATE.md` and give the user a short summary: pages visited, APIs found, transactions still without APIs, write calls not discovered.

## Do not
- Do not generate a performance script. The catalogue is the input for the next step.
- Do not keep screenshots, HAR files or notes containing credentials or personal data.
