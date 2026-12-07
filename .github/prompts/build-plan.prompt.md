---
description: Generate a Performance Test Plan (test-plan.md) from the project BRD, environment config, and API catalogue.
---

Generate the Performance Test Plan for the active project:

1. Run `python tools/testplan.py <project-dir>` to create or refresh `test-plan.md` and `test-plan.html`.
2. Summarize the test types, VU progression, active vs. deferred transactions, abort triggers, and any remaining open items requiring sign-off.
