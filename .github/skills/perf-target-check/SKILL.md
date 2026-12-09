---
name: perf-target-check
description: Check that the target answers the API catalogue's read calls (one request per API, read-only) with tools/targetcheck.py and report any difference between the catalogue and the target. Use for stage 4 (target check) of the performance flow.
argument-hint: 'project folder, e.g. projects/PST/toolshop'
---

# Target check (stage 4)

1. Run `python tools/next.py <project folder>`. If the next stage is not stage 4, say where the project stands and stop.
2. If the active environment's `authorisation` is `not_confirmed`, stop and tell the user. Never change it.
3. If the catalogue has calls that need a login, the user exports the variables named in `credentials_env_vars` and runs the command in their own terminal (it sends one login POST). Show the exact command and a copy-paste example reply such as `Exported; I will run the check myself`. Never ask for the values.
4. Otherwise run `python tools/targetcheck.py <project folder>` (read calls only, one request per API). Report the result and every difference between the catalogue and the target. An unexplained difference is a human decision; do not edit the catalogue to hide it.
5. Never type a URL; the target comes from `environments.yaml`. Never send load.
