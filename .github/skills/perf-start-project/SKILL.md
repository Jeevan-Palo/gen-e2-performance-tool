---
name: perf-start-project
description: "Start a new client performance project and run it end to end through the client pack. Slash command /perf-start-project; run only when the user invokes it."
argument-hint: 'client and app, e.g. client PST, app Toolshop'
disable-model-invocation: true
---

Start a new performance testing project and continue end to end through the client pack.

0. Before starting the workflow, check whether `.venv` exists and whether `.venv/bin/python -c "import yaml"` succeeds (Windows: `.venv\Scripts\python.exe -c "import yaml"`). If either check fails, run `./setup.sh` on macOS/Linux or `powershell -File setup.ps1` on Windows. Stop and show the setup error if the script fails; do not retry it. After setup succeeds, use the `.venv` interpreter for all harness commands and confirm readiness with `tools/doctor.py`.
1. Ask me in one message for: client name, application name, environment URL and owner, whether I authorise testing it, and the source documents to place in `sources/`.
2. Create `projects/<client>/<app>/` with a `sources/` folder, copy `templates/brd.template.yaml` to `brd.yaml` and `templates/environments.template.yaml` to `environments.yaml`, and create `STATE.md` with stage "1. Collect requirements".
3. When the sources are ready, read them (`perf-brd`). Then send me ONE message with:
   - only the business facts still missing (`python tools/brd.py questions`), each with its copy-paste example;
   - the advised technical values (`python tools/brd.py advise`) as a table to accept or change;
   - the run plan to approve (load steps, durations, discovery write actions, build the pack if targets are missed), with a ready-to-accept example.
4. Apply my answers, then follow `.github/skills/perf-end-to-end/SKILL.md`: loop on `tools/next.py projects/<client>/<app>` using the `.venv` interpreter and do every PROCEED stage in order without stopping, until `ALL STAGES DONE`.
5. Stop only for the decisions listed in the end-to-end skill (authorisation, a failed smoke run, an aborted or errored run, a write action or load step outside the approved plan, an unexplained target-check difference). Never decide those for me.
6. After the client pack is built, tell me where it is and to read the cover before sharing it.
