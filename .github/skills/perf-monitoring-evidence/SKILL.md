---
name: perf-monitoring-evidence
description: Collect server-side CPU and memory evidence during a run, from the monitoring source set in environments.yaml (docker_stats, Azure, AWS CloudWatch and Dynatrace are built; client APM is not built yet). Use during stage 7 (load runs) of the performance flow.
---

# Monitoring evidence (stage 7)

Monitoring is collected automatically by `tools/runk6.py` (or `tools/runjmeter.py`) while a run is in progress. The source comes from `environments.yaml` (`monitoring.source`) of the active environment. The data is saved as `runs/<run-id>/monitoring.json` and appears in section 4 of `report.html`.

## Sources
- `docker_stats` (built): samples CPU and memory of the listed Docker containers (`monitoring.containers`, every `interval_seconds`) and of k6 itself, so we can tell whether the load generator was the bottleneck. CPU % follows Docker: 100% = one core.
- `azure` (built): Azure Monitor metrics through the `az` CLI, using the user's existing `az login`. Each entry of `monitoring.resources` has a `name` (label in the report) and a full resource `id`.
- `aws` (built): CloudWatch metrics through the `aws` CLI, using an AWS CLI profile or SSO (`monitoring.region`, optional `monitoring.profile`). Each resource has a `name`, a `namespace` (such as `AWS/ECS`) and `dimensions`.
- `dynatrace` (built): Dynatrace Metrics API v2 at `monitoring.url`; the token (scope `metrics.read`) is read from the env var NAMED in `monitoring.token_env_var`. Each resource has a `name` and an `entity` id (such as `HOST-0123456789ABCDEF`).
- For the three cloud sources the load generator is still sampled locally, and after the run `monitor.py` queries the run's UTC window (at `interval_seconds` 60 or 300), waiting up to `settle_seconds` (default 180) for late metrics. `cpu_metric`, `memory_metric` and `memory_unit` are optional where `tools/monitor.py` has a default for the resource type (Azure App Service plan, Container Apps, AKS, PostgreSQL/MySQL flexible server, SQL database, VM CPU; AWS ECS, EC2 CPU, RDS CPU; Dynatrace HOST and PROCESS_GROUP_INSTANCE); otherwise `envconf.py check` asks for them. Cloud CPU % is the provider's percent of the resource's capacity, not Docker's 100% = one core.
- `client_apm` (NOT built yet): `runk6.py` and `runjmeter.py` say so and collect nothing. Do not pretend otherwise and never invent CPU or memory figures.
- `none`: nothing is collected; the report says so.

## Before a run
1. Run `python tools/monitor.py check projects/<client>/<app>`. For docker_stats it prints one sample per container; for azure, aws and dynatrace it queries the last 15 minutes of every resource.
2. If it reports a problem (Docker not running, container name wrong, not logged in to `az`/`aws`, token env var not set, wrong resource id), tell the user and stop. Do not start the run unless the user says to continue without monitoring.

## After a run
Read the `MONITORING:` line of the runk6 or runjmeter output. Tell the user: samples collected, or why not. The report is built automatically.

## Setting up a cloud source
Ask the user, in one message, for the resources to watch and how access is granted, with a copy-paste example such as
`source: azure; resources: shop-plan = /subscriptions/1111-2222/resourceGroups/shop-rg/providers/Microsoft.Web/serverfarms/shop-plan; access: az login done as qa@client.com`
or `source: aws; region ap-southeast-1; profile shop-staging; resources: shop-api = AWS/ECS ClusterName=shop ServiceName=shop-api`
or `source: dynatrace; url https://abc12345.live.dynatrace.com; token in env var DT_API_TOKEN; resources: shop-api-host = HOST-0123456789ABCDEF`.
Write the block as in `templates/environments.template.yaml`, then run `python tools/envconf.py check` and `python tools/monitor.py check`. Credentials are never written to any file: only environment variable NAMES go in `environments.yaml`. Every collector writes the same `monitoring.json` structure so the report works unchanged.

## Do not
- Do not edit `monitoring.json` or any run file.
- Do not describe CPU or memory results as healthy or unhealthy by yourself; state the figures and the limits in the report.
- Do not collect from systems the user has not named.
