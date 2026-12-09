# Performance Harness: Overview

A repeatable way to go from client documents to a tested k6 load run and a client pack. Copilot drafts the work in VS Code. Python tools check it, run it and report it against fixed rules. Setup, ground rules and troubleshooting are in the [README](../README.md).

## How it works

- **Instructions** ([.github/copilot-instructions.md](../.github/copilot-instructions.md)): the rules Copilot always follows.
- **Skills** ([.github/skills/](../.github/skills)): one guide per stage, and each one is also a slash command (`/perf-brd`, `/perf-api-catalogue`, `/perf-k6-run`, ...); `/perf-start-project` and `/perf-check-setup` run only when typed. Skills replace the former prompt files, which VS Code supports only in the deprecated Local harness. [end-to-end](../.github/skills/perf-end-to-end/SKILL.md) loops on `tools/next.py` and calls the others.
- **Agents** ([.github/agents/](../.github/agents)): optional. one agent per stage, driven by `perf-orchestrator`: `perf-intake` (1), `perf-environment` (2), `perf-discovery` (3), `perf-target-checker` (4), `perf-scripter` (5), `perf-smoke-runner` (6), `perf-load-runner` (7), `perf-reporter` (8), `perf-packager` (9). The agents for stages 4 and 6-9 have no edit tool, so they cannot change run files, reports or the pack. `perf-html-presenter` builds branded HTML slide decks and delivery plans with the `perf-html-presentation` and Gen-e2 skills.
- **Tools** ([tools/](../tools)): deterministic Python. `status.py` is the source of truth for which stage is done; `next.py` turns it into one next action and the human gates; `doctor.py` checks the machine.
- **Projects** (`projects/<client>/<app>/`): one folder per client application with its sources, BRD, environments, catalogue, script, runs and pack.

## Stages

| # | Stage | Slash command or skill | Tool |
|---|---|---|---|
| 1 | BRD (intake, gap questions, Word file for the client, mandatory test plan) | `perf-brd` | `brd.py`, `brdexport.py`, `testplan.py` |
| 2 | Environment and authorisation | `perf-environment-setup` | `envconf.py` |
| 3 | API catalogue | `perf-api-catalogue`, `perf-api-discovery-browser` | `catalogue.py` |
| 4 | Target check (read-only) | `perf-target-check` | `targetcheck.py` |
| 5 | Load script (k6 or JMeter) | `perf-k6-script-builder` or `perf-jmeter-script-builder` | `k6check.py` / `jmetercheck.py` |
| 6 | Smoke run | `perf-k6-run` or `perf-jmeter-run` | `runk6.py` / `runjmeter.py` |
| 7 | Load runs and monitoring | `perf-k6-run` or `perf-jmeter-run`, `perf-monitoring-evidence` | `runk6.py` / `runjmeter.py`, `monitor.py` |
| 8 | Report | `perf-report-builder` | `report.py` |
| 9 | Client pack | `perf-client-pack` | `clientpack.py` |

Start with `/perf-check-setup` once, then `/perf-end-to-end` (or `/perf-start-project` for a new project).

## Flow chart: start, Copilot files and data files per stage

Start with setup once (`/perf-check-setup`), then `/perf-start-project`. After that the loop in [end-to-end](../.github/skills/perf-end-to-end/SKILL.md) runs `tools/next.py` after every stage, and `/perf-end-to-end` resumes a project later.

- Purple = Copilot files that drive the stage (instructions, slash command, skills, agent). `.github/copilot-instructions.md` is loaded on every request. Skill (including slash command) and agent names are folders or files under `.github/skills/` and `.github/agents/`.
- Grey = data files read. Green = data files written. Red = human gates where `tools/next.py` stops. Blue = the stage and its tool.
- Data paths are inside `projects/<client>/<app>/` unless they start with `templates/` or `.github/`. `STATE.md` is updated at the end of every stage.

```mermaid
flowchart TD
    classDef stage fill:#dbeafe,stroke:#1d4ed8,color:#000
    classDef gate fill:#fee2e2,stroke:#b91c1c,color:#000
    classDef file fill:#f3f4f6,stroke:#6b7280,color:#000
    classDef out fill:#dcfce7,stroke:#15803d,color:#000
    classDef cop fill:#ede9fe,stroke:#6d28d9,color:#000

    subgraph SETUP["0 - Setup, once per machine"]
        direction TB
        SU1["setup.sh or setup.ps1<br/>creates .venv from requirements.txt"]:::stage
        SU2["/perf-check-setup<br/>.github/skills/perf-check-setup/SKILL.md<br/>tool: tools/doctor.py"]:::stage
        SUF[(".vscode/settings.json, .vscode/extensions.json")]:::file
        SUF --> SU1
        SU1 --> SU2
    end

    subgraph BEGIN["Start - new project"]
        direction TB
        RULES["ALWAYS LOADED<br/>.github/copilot-instructions.md - the 17 rules"]:::cop
        SP["/perf-start-project<br/>.github/skills/perf-start-project/SKILL.md"]:::cop
        TPL[("templates/brd.template.yaml, templates/environments.template.yaml")]:::file
        NEWP[("projects/CLIENT/APP/ - sources/, brd.yaml, environments.yaml, STATE.md")]:::out
        RULES --- SP
        TPL --> SP
        SP --> NEWP
    end

    SETUP --> BEGIN
    BEGIN --> LOOP

    LOOP{{"LOOP after every stage<br/>skill: .github/skills/perf-end-to-end/SKILL.md<br/>tool: tools/next.py (built on tools/status.py)<br/>PROCEED = do the stage, STOP = ask the human<br/>Resume later: /perf-end-to-end (.github/skills/perf-end-to-end/SKILL.md)<br/>or agent .github/agents/perf-orchestrator.agent.md"}}:::gate

    LOOP --> S1

    subgraph ST1["Stage 1 - BRD"]
        direction TB
        C1["COPILOT FILES<br/>skills: perf-brd, perf-brd<br/>agent: perf-intake"]:::cop
        F1a[("sources/ - client files")]:::file
        F1b[("templates/brd.template.yaml")]:::file
        S1["tools: brd.py (check, questions, advise, render)<br/>brdexport.py"]:::stage
        G1{{"GATES: sources, business_facts"}}:::gate
        O1[("brd.yaml, brd.md, open-items.md, STATE.md")]:::out
        O1b[("client-pack/brd-confirmation-vN.docx")]:::out
        C1 --- S1
        F1a --> S1
        F1b --> S1
        S1 --- G1
        S1 --> O1
        S1 --> O1b
    end

    ST1 --> S2

    subgraph ST2["Stage 2 - Environment"]
        direction TB
        C2["COPILOT FILES<br/>skill: perf-environment-setup (the user decides the values)<br/>agent: perf-environment"]:::cop
        F2a[("templates/environments.template.yaml")]:::file
        S2["tool: envconf.py (check, show, use)"]:::stage
        G2{{"GATES: environment, authorisation"}}:::gate
        O2[("environments.yaml")]:::out
        C2 --- S2
        F2a --> S2
        S2 --- G2
        S2 --> O2
    end

    ST2 --> S3

    subgraph ST3["Stage 3 - API catalogue"]
        direction TB
        C3["COPILOT FILES<br/>skill: perf-api-catalogue<br/>agent: perf-discovery"]:::cop
        S3{"Which API source?<br/>asked via perf-api-catalogue"}:::stage
        F3a[("sources/ - Postman collection and environment file")]:::file
        F3b[("sources/ - OpenAPI or Swagger file, API list document")]:::file
        F3c[("sources/ - HAR recording")]:::file
        K1["skill: perf-api-catalogue (Postman)<br/>tool: catalogue.py import-postman"]:::stage
        K2["skill: perf-api-catalogue (OpenAPI or document)<br/>tool: catalogue.py import-openapi, or by hand from a document"]:::stage
        K3["skill: perf-api-discovery-browser<br/>tool: catalogue.py import-har"]:::stage
        BR["BROWSER DISCOVERY - no API files<br/>skill: perf-api-discovery-browser<br/>agent: perf-discovery<br/>MCP: Playwright, .vscode/mcp.json (optional, needs Node.js)<br/>read-only, only if environment is authorised"]:::stage
        G3{{"GATES: authorisation, write action outside run_plan.discovery_actions"}}:::gate
        T3[("templates/api-catalogue.template.yaml, brd.yaml transaction ids")]:::file
        CK["tool: catalogue.py check"]:::stage
        O3[("api-catalogue.yaml")]:::out
        C3 --- S3
        S3 -->|Postman| K1
        S3 -->|OpenAPI, document| K2
        S3 -->|HAR| K3
        S3 -->|nothing usable| BR
        F3a --> K1
        F3b --> K2
        F3c --> K3
        BR --- G3
        T3 --> CK
        K1 --> CK
        K2 --> CK
        K3 --> CK
        BR --> CK
        CK --> O3
    end

    ST3 --> S4

    subgraph ST4["Stage 4 - Target check, read-only"]
        direction TB
        C4["COPILOT FILES<br/>skill: end-to-end<br/>skill: perf-target-check<br/>agent: perf-target-checker (no edit tool)"]:::cop
        F4a[("api-catalogue.yaml")]:::file
        F4b[("environments.yaml - base_url, credentials_env_vars names")]:::file
        S4["tool: targetcheck.py<br/>one request per read API"]:::stage
        G4{{"GATES: authorisation, credentials"}}:::gate
        O4[("target-check.json; environments.yaml verified note")]:::out
        C4 --- S4
        F4a --> S4
        F4b --> S4
        S4 --- G4
        S4 --> O4
    end

    ST4 --> S5

    subgraph ST5["Stage 5 - load script (k6 or JMeter), never run here"]
        direction TB
        C5["COPILOT FILES<br/>skill: perf-k6-script-builder or perf-jmeter-script-builder<br/>agent: perf-scripter"]:::cop
        F5a[("brd.yaml")]:::file
        F5b[("api-catalogue.yaml")]:::file
        F5c[("reference-skeleton.js (k6) or reference-skeleton.jmx (JMeter)")]:::file
        S5["tool: k6check.py or jmetercheck.py"]:::stage
        O5[("k6/script.js, k6/requirement-map.yaml<br/>or jmeter/test-plan.jmx, jmeter/requirement-map.yaml")]:::out
        C5 --- S5
        F5a --> S5
        F5b --> S5
        F5c --> S5
        S5 --> O5
    end

    ST5 --> S6

    subgraph ST6["Stage 6 - Smoke run, 1 user"]
        direction TB
        C6["COPILOT FILES<br/>skill: perf-k6-run or perf-jmeter-run<br/>agent: perf-smoke-runner (no edit tool)"]:::cop
        F6a[("k6/script.js or jmeter/test-plan.jmx")]:::file
        F6b[("environments.yaml - base_url, max_vus, authorisation")]:::file
        S6["tool: runk6.py or runjmeter.py --profile smoke"]:::stage
        G6{{"GATES: authorisation, failed_run"}}:::gate
        O6[("runs/RUN-ID/ - run.json, summary.json, k6-output.txt or results.jtl, report.html")]:::out
        C6 --- S6
        F6a --> S6
        F6b --> S6
        S6 --- G6
        S6 --> O6
    end

    ST6 --> S7

    subgraph ST7["Stage 7 - Load runs and monitoring"]
        direction TB
        C7["COPILOT FILES<br/>skills: perf-k6-run or perf-jmeter-run, perf-monitoring-evidence<br/>agent: perf-load-runner (no edit tool)"]:::cop
        F7a[("environments.yaml - run_plan, monitoring")]:::file
        F7b[("k6/script.js or jmeter/test-plan.jmx")]:::file
        S7["tools: runk6.py or runjmeter.py --profile load, monitor.py<br/>steps up to the peak, samples CPU and memory"]:::stage
        G7{{"GATES: run_plan, failed_run, targets_missed"}}:::gate
        O7[("runs/RUN-ID/ - run.json, summary.json, k6-output.txt or results.jtl, monitoring.json")]:::out
        C7 --- S7
        F7a --> S7
        F7b --> S7
        S7 --- G7
        S7 --> O7
    end

    ST7 --> S8

    subgraph ST8["Stage 8 - Report"]
        direction TB
        C8["COPILOT FILES<br/>skill: perf-report-builder<br/>agent: perf-reporter (no edit tool)"]:::cop
        F8a[("runs/RUN-ID/ - run.json, summary.json, monitoring.json")]:::file
        F8b[("brd.yaml, k6/ or jmeter/requirement-map.yaml, environments.yaml")]:::file
        S8["tool: report.py<br/>automatic after every run"]:::stage
        O8[("runs/RUN-ID/report.html")]:::out
        C8 --- S8
        F8a --> S8
        F8b --> S8
        S8 --> O8
    end

    ST8 --> S9

    subgraph ST9["Stage 9 - Client pack, never sent"]
        direction TB
        C9["COPILOT FILES<br/>skill: perf-client-pack<br/>agent: perf-packager (no edit tool)"]:::cop
        F9a[("brd.yaml and every runs/RUN-ID/ folder")]:::file
        S9["tool: clientpack.py<br/>refuses on secret-like text"]:::stage
        O9[("client-pack/APP-RUN-ID/ - index.html, brd.html, runs/, manifest.json, plus .zip")]:::out
        C9 --- S9
        F9a --> S9
        S9 --> O9
    end

    ST9 --> DONE(["ALL STAGES DONE - read the cover before sharing"])
```

## Rules that always apply

- No invented values. Anything not in a source or in your answer stays empty and is asked about.
- No real personal or payment data, and no passwords or tokens in any file.
- Discovery is read-only. No load is sent until the test is approved and the environment is authorised.
- Stated, assumed and open items are kept separate.
- Nothing is sent to the client or anyone else by the harness.

## Example projects

`projects/_example/` is the only project tracked in git (a neutral fixture for a first dry run with `python tools/brd.py check projects/_example/brd.yaml`). Real client projects live under `projects/` locally but are git-ignored; `python tools/status.py <project>` shows the current stage of any of them.
