---
mode: agent
description: Generate the load script (k6 or JMeter) for a project (stage 5)
---
Build the load script for the project I name (ask me which one if unclear). The engine is `engine` of the active environment in `environments.yaml` (blank means k6).

1. Run `python tools/brd.py check` and `python tools/catalogue.py check` for the project. If either reports issues, stop and tell me.
2. Follow `.github/skills/perf-k6-script-builder/SKILL.md`, starting from `reference-skeleton.js` (engine k6), or `.github/skills/perf-jmeter-script-builder/SKILL.md`, starting from `reference-skeleton.jmx` (engine jmeter).
3. Run `python tools/k6check.py <project folder>` (or `python tools/jmetercheck.py <project folder>`) and fix issues until it says OK.
4. Do not run k6 or JMeter and do not send any requests. Show me the command to run the smoke test, and a short summary: transactions, mix, thresholds, abort rules.
5. If something needed is missing or unclear (for example a test data source), ask me with a copy-paste example answer; never guess.
