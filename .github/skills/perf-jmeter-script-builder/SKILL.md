---
name: perf-jmeter-script-builder
description: Generate a JMeter test plan (jmeter/test-plan.jmx) and its requirement map from brd.yaml and api-catalogue.yaml, with a smoke/load switch, a user cap and abort rules. Use for stage 5 (script) of the performance flow when the environment's engine is jmeter. Does not run the test.
argument-hint: 'project folder, e.g. projects/PST/toolshop'
---

# JMeter script builder (stage 5, engine `jmeter`)

Use this skill when the active environment in `environments.yaml` has `engine: jmeter`. For `engine: k6` use `perf-k6-script-builder`.
Inputs: `projects/<client>/<app>/brd.yaml` and `api-catalogue.yaml`. Both checks must pass first:
`python tools/brd.py check <brd.yaml>` and `python tools/catalogue.py check <catalogue>`. If not, stop and tell the user.
Outputs: `projects/<client>/<app>/jmeter/test-plan.jmx` and `jmeter/requirement-map.yaml`.

If `datasets:` are defined in `api-catalogue.yaml`, run `python tools/testdata.py projects/<client>/<app>` first to generate synthetic CSV pools in `data/`.

Start from `.github/skills/perf-jmeter-script-builder/reference-skeleton.jmx` (tested with JMeter 5.6.3). Keep its structure and guards; adapt the CONFIG variables, the `MIX and test data` script, the setUp calls and the transaction blocks. Write the `.jmx` as XML text: every test element is followed by its own `<hashTree>`, and `<`, `>` and `&` inside Groovy scripts are written `&lt;`, `&gt;` and `&amp;`.

## Naming contract (the runner and the report depend on it)
`tools/runjmeter.py` turns `results.jtl` into the same metrics a k6 run produces, by name:
- Each BRD transaction is one **Transaction Controller named exactly after its id** (`T1`), with "Generate parent sample" and "Include duration of timer" both off. Its rows become `transaction_duration{transaction:T1}`.
- Each call is one **HTTP Request named exactly after its catalogue id** (`API-001`), inside the Transaction Controller of its transaction. Its rows become `http_req_duration{api:API-001}`; all requests together give `http_req_failed` and `http_req_duration`.
- Untimed calls in the setUp Thread Group are named starting with `setup` (for example `setup: collect ids`); they count as requests but get no per-API row.
- Status 429 and 503 count as `blocked_responses`.

## Procedure
1. Read the BRD: active transactions, traffic shares, think time, load profile, peak users, requirements, abort conditions. Requirements whose notes say "deferred" are skipped.
2. Read the catalogue: for each active transaction, follow `flows` order. JMeter core has no parallel requests: APIs listed under `parallel` are sent one after another in the same Transaction Controller (the runner notes this in the report).
3. Write `jmeter/test-plan.jmx`:
   - Target only from the `BASE_URL` property: Test Plan variable `BASE_URL = ${__P(BASE_URL)}`; every HTTP Request has an empty Server Name and a path that starts with `${BASE_URL}`. No literal URLs. No credentials: read secrets with `${__P(NAME)}` and never store them in `props`.
   - `PROFILE = ${__P(PROFILE,smoke)}`: `smoke` = 1 user, 1 pass over every transaction (If Controllers let every transaction run); `load` = the weighted mix, one transaction per iteration. Keep `MAX_VUS = Math.min(<cap from BRD abort conditions>, VUS)`, `RAMP_UP`, `DURATION` and `LOOPS` from the skeleton; the users Thread Group uses `${MAX_VUS}`, `${RAMP_UP}`, the scheduler with `${DURATION}`, and `${LOOPS}`.
   - Traffic mix weights = BRD traffic shares (the `MIX` list in the `MIX and test data` script). Think time = BRD think time (`THINK_MIN_MS`, `THINK_RANGE_MS`), in a Flow Control Action after each Transaction Controller so it is never timed.
   - Values one call needs from another (ids, tokens) follow `dynamic_values` in the catalogue: JSON Extractor post-processors. Values collected before the test go in the setUp Thread Group (`on_sample_error: stoptestnow`) and are shared through `props`; a token is per user (`vars`), fetched untimed on the user's first iteration.
   - Test data only from values in the catalogue or given by the user, or a CSV Data Set Config reading `../data/<file>.csv` (the path is relative to the `.jmx`). Never real personal data.
   - Calls with `safe_to_load` of `no` or `conditional`, or deferred transactions, are not in the test plan. Methods are exactly as catalogued; unusual ones such as QUERY are enabled by the runner.
   - Keep the Thread Group level Response Assertion `status is 2xx` (with "Ignore status" on). Add no listeners (View Results Tree, Summary Report, Backend Listener): the runner writes `results.jtl` itself.
4. Write `jmeter/requirement-map.yaml`:
   ```yaml
   requirements:   # one entry per active requirement; the report reads these
     - {requirement: PR-01, metric: "transaction_duration{transaction:T2}", threshold: "p(95)<2000"}
     - {requirement: PR-03, metric: http_req_failed, threshold: "rate<0.01"}
   abort:          # BRD abort conditions; runjmeter.py stops JMeter when one is crossed after its delay (load profile)
     - {metric: http_req_failed, threshold: "rate<0.02", delay: 1m}
     - {metric: "transaction_duration{transaction:T2}", threshold: "p(95)<6000", delay: 2m}
   ```
   Thresholds use the BRD value in milliseconds and the BRD percentile. A 429/503 response always stops the run (both profiles); it needs no entry. The smoke profile is judged on function only (every request succeeds, nothing blocked); response-time targets apply to load runs.
5. Run `python tools/jmetercheck.py projects/<client>/<app>` and fix every issue. Repeat until it says OK.
6. Update `STATE.md` (stage "5. Script written", date). Tell the user the next step is the smoke run with `python tools/runjmeter.py projects/<client>/<app> --profile smoke` (see `perf-jmeter-run`).

## Do not
- Do not run JMeter or send any request in this step. Running is a separate step.
- Do not change `brd.yaml` or the catalogue to make the test plan fit. Report a mismatch to the user.
- Do not invent endpoints, fields, headers or test data.
- Do not remove the smoke profile, the user cap, the status assertion or the abort rules, and do not use plugin thread groups (the runner controls only the standard Thread Group).
