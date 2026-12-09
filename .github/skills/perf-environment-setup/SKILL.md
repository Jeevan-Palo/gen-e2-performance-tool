---
name: perf-environment-setup
description: Fill and check environments.yaml for a project (URL, owner, authorisation, limits, monitoring, test windows, test data, credential variable names) with tools/envconf.py, never deciding values or authorisation for the user. Use for stage 2 (environment) of the performance flow.
argument-hint: 'project folder, e.g. projects/PST/toolshop'
---

# Environment (stage 2)

Environment facts live only in `projects/<client>/<app>/environments.yaml` (template `templates/environments.template.yaml`), never in `brd.yaml`.

1. Run `python tools/next.py <project folder>`. If stage 1 is not done, stop and say so.
2. Ask in ONE message, each item with a copy-paste example (for example `URL https://staging.example.com, owner Jane Doe (QA lead)`), for whatever `environments.yaml` still lacks: URL, owner, limits, monitoring source, test windows, test data, credential variable NAMES. Never guess a value and never store credentials, tokens or passwords.
3. Never set `authorisation` yourself. Only when the user states it in this chat, write `authorisation` and record their statement and the date in `authorisation_note`. Ask with an example such as `Yes, I confirm testing the <environment name> environment is authorised`.
4. Run `python tools/envconf.py check <project folder>` and show the result. Switch environments only with `python tools/envconf.py use <project folder> <name>`.
5. Update `STATE.md` (stage, date, what is blocking). Stage 2 sends no request.
