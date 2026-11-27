---
name: test-plan-builder
description: Builds a structured, reviewable Performance Test Plan (test-plan.md) from brd.yaml, environments.yaml, and api-catalogue.yaml prior to load test execution.
---

# Test Plan Builder Skill

Use this skill after BRD intake, environment configuration, and API cataloguing so stakeholders have a clear **Performance Test Plan** before running scripts.

## Steps
1. Read `brd.yaml`, `environments.yaml`, and `api-catalogue.yaml` from the active project directory.
2. Run `python tools/testplan.py <project-dir>` to generate `test-plan.md`.
3. Review workload steps, transaction mix, endpoint coverage, and abort conditions against any open items in `open-items.md`.
4. Present `test-plan.md` for Environment/Ops and Business sign-off before executing Load, Stress, Spike, or Endurance runs.
