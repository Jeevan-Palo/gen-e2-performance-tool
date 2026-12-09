---
mode: agent
description: Run the load test (k6 or JMeter) for a project (stages 6-7)
---
Run the performance test for the project I name (ask me which one if unclear), following `.github/skills/perf-k6-run/SKILL.md`, or `.github/skills/perf-jmeter-run/SKILL.md` when `engine` of the active environment is jmeter.

1. Do the preflight (k6 or JMeter installed, the checks pass).
2. Ask me for the number of users and durations if I did not give them, with a copy-paste example such as `users 2, 4, 5; ramp 30s, steady 3m, ramp-down 30s`.
3. Run smoke first, then the load run I asked for, only through `tools/runk6.py` (or `tools/runjmeter.py` for JMeter).
4. Tell me the outcome in plain words with p95 and p99 per transaction, and wait for my instruction before doing anything else.
