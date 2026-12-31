# EDXSO | Asynchronous video generation

**DevSecOps & Product Security Intern · Assignment 1**

This local demo accepts a product description, returns a job ID immediately and lets a worker simulate video generation for 30–90 seconds. A successful job costs **10 credits**. A retry with the same account and idempotency key returns the existing job. A completed job produces a simulated `demo://` URI. No video file or paid AI service is involved.

[Run the demo](#quick-start) · [Architecture](#system-architecture) · [Load results](#task-4--load-test) · [Security evidence](#task-6--application-security-and-ip-protection) · [Incident response](#incident-response-runbook)

| Recorded result | What the measurement covers |
| --- | --- |
| [50 accepted requests at 16.20 requests/s](load-tests/summary-50vus.json) | Job submission in one k6 run. Worker completion time was outside the measurement. |
| [90 available · 0 reserved · 10 spent](docs/security/evidence/worker.txt) | One fictional job settled once despite repeat submissions. |
| [3 successful reads · 2 HTTP 429 responses](docs/security/evidence/edge.txt) | Five consecutive reads through the local Nginx gateway. |

## Assignment guide

| Task | Implementation and evidence | Coverage |
| --- | --- | --- |
| 1. Background jobs | [API](backend/app/main.py), [worker](backend/worker/tasks.py), [reconciliation](backend/app/reconcile.py) | Successful settlement and duplicate handling demonstrated. Failure and retry timing need an end-to-end test. |
| 2. Infrastructure | [Compose](docker-compose.yaml), [setup](scripts/setup.ps1), [deployment](scripts/deploy.ps1) | [Docker Desktop shows six running services](#deployment-evidence). Rollback requires a known-good source revision. |
| 3. Monitoring | [Dashboard](monitoring/grafana-dashboard.json), [rules](monitoring/alert-rules.yml), [monitoring notes](docs/MONITORING.md) | [Live dashboard and firing alert](#monitoring-evidence) captured. Four operational rules configured. |
| 4. Load testing | [k6 script](load-tests/generate-load.js), [recorded summary](load-tests/summary-50vus.json) | [50-VU results](#load-test-evidence) and a separate queue snapshot. Matched before/after runs are pending. |
| 5. Incident analysis | [Blameless postmortem](docs/incident-postmortem.md) | Fictional timeline, impact, corrective actions, owners and refund plan. |
| 6. Application security | [Trust boundaries](docs/security/security-architecture.md), [findings](docs/security/security-findings-register.md) | Separate secured demo, measured controls and limitations below. |
| 7. Security automation | [GitHub Actions](.github/workflows/security.yml), [response runbook](#incident-response-runbook) | [GitHub Actions run #1](#github-actions-evidence) passed with two warnings. Scanning, security alerts and merge enforcement remain open. |

## System architecture

The two Compose projects have **separate databases, queues and workers**. Use the standard stack for monitoring and the secured stack for authenticated tests. Only the second stack passes through Nginx.

```mermaid
flowchart TB
    C["Local API client · PowerShell / Python / k6"]
    subgraph standard["Standard demo · docker-compose.yaml"]
        A["FastAPI · 8000"] -->|Reserve credits| D[(PostgreSQL)]
        A -->|Enqueue| R[(Redis)]
        R --> W[RQ worker]
        W -->|Settle credits| D
        P[Prometheus] -->|Scrape| A
        P -->|Scrape| W
        G[Grafana] -->|Query| P
    end
    subgraph secure["Secured demo · compose.task6.yaml"]
        E["Nginx · 18000"] --> B[FastAPI with bearer authentication]
        B --> S[(PostgreSQL)]
        B --> T[(Redis)]
        T --> U[RQ worker]
        U --> S
        M[Migration service] --> S
    end
    C -->|Shared account| A
    C -->|Authenticated requests| E
```

There is no separate browser frontend in the submitted workflow. The client boundary is represented by API calls. Monitoring in the standard stack does not automatically observe the secured stack.

## Quick start

Use Docker Desktop with Linux containers and Docker Compose v2. The examples use PowerShell from the repository root. Python 3.11 or newer runs the local secured-demo helper. k6 is needed only for the load test. Local HTTP and fictional accounts are intended for a trusted development machine.

### Standard stack

1. Start Docker Desktop and create the local configuration.

   ```powershell
   .\scripts\setup.ps1
   ```

2. Edit the generated `.env`. The setup script leaves an existing file untouched. Use [the template](.env.example) for the variable names and add `GRAFANA_ADMIN_PASSWORD` locally.

   | Variable | Local configuration |
   | --- | --- |
   | `POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD` | Choose a database name, local account and unique password before first startup. |
   | `DATABASE_URL` | Use `postgresql+psycopg://<user>:<encoded-password>@postgres:5432/<database>` with matching values. |
   | `REDIS_URL` | Use `redis://redis:6379/0` inside Compose. |
   | `SIMULATE_GENERATION_FAILURE` | Set to `false` for the normal demo. |
   | `GRAFANA_ADMIN_PASSWORD` | Choose a separate password before Grafana initializes its volume. |

3. Build, launch and check the API. Wait for the health check to pass before submitting work.

   ```powershell
   .\scripts\deploy.ps1
   docker compose ps
   Invoke-RestMethod http://127.0.0.1:8000/health
   ```

   Expect `status=healthy` and `service=edxso-api`. This response establishes API liveness. A completed job is the end-to-end check.

### Secured stack

Use this independent project for Task 6. It can run without the standard stack. The initialization helper generates local credentials once in the ignored `.task6/local.env`. Preserve this file with the corresponding database volume.

```powershell
python scripts/task6_local.py init
$t6 = @('--env-file', '.task6/local.env', '-f', 'compose.task6.yaml')
docker compose @t6 build api
docker compose @t6 up -d --wait
docker compose @t6 ps -a
Invoke-RestMethod http://127.0.0.1:18000/health
python scripts/task6_local.py job
```

The migration container should exit successfully after creating the schema and roles. The Python client obtains a fresh challenge, submits twice with one stable key, polls the job and checks the balance. The fixture expects a fresh 100-credit account with no unrelated spending. Repeating the same fixture can return the previously completed job.

For a separate quota check, leave the credits route idle for 60 seconds and run `python scripts/task6_local.py quota` once. The helper makes five requests to the fictional account and expects three successes and two rate limits.

## Task 1 · Job lifecycle and credits

| API operation | Expected behavior |
| --- | --- |
| `POST /api/generate` | Accept JSON with a product name and an optional prompt. Require an `Idempotency-Key`. Return HTTP 202 and a job ID on acceptance. |
| `GET /api/jobs/{job_id}` | Return status, attempt count and result details for the resolved owner. |
| `GET /api/demo/credits` | Return available, reserved and spent credits. |
| `GET /api/challenge` | Secured stack only. Issue a short-lived value for the next generation request. |

### Submit one fictional job

The following example targets the standard shared demo. Each fresh key can spend ten demo credits. Reuse the same key if retrying the same operation.

```powershell
$base = 'http://127.0.0.1:8000'
$headers = @{ 'Idempotency-Key' = [guid]::NewGuid().ToString() }
$body = @{ product_name = 'Fictional pencil' } | ConvertTo-Json
$job = Invoke-RestMethod -Method Post -Uri "$base/api/generate" -Headers $headers -ContentType 'application/json' -Body $body
$job.job_id
Invoke-RestMethod "$base/api/jobs/$($job.job_id)"
Invoke-RestMethod "$base/api/demo/credits"
```

Repeat the last two reads after processing. A successful first job on a fresh account follows this ledger.

| State | Available | Reserved | Spent |
| --- | ---: | ---: | ---: |
| Initial | 100 | 0 | 0 |
| Queued or processing | 90 | 10 | 0 |
| Completed | 90 | 0 | 10 |
| Failed instead of completed | 100 | 0 | 0 |

[The data model](backend/app/models.py) enforces a unique account and idempotency key pair. The API locks the user row before reserving credits. A balance below ten returns HTTP 402. A queue submission failure triggers release and HTTP 503. The worker locks the job and skips settlement for terminal records.

The API requests up to two RQ retries with 5- and 10-second intervals. Confirm scheduler behavior and failure callback ordering before relying on delayed retries. [The reconciliation utility](backend/app/reconcile.py) marks queued or processing jobs older than ten minutes as failed and releases their reservations. It runs manually. Check the live queue and worker first because a long backlog can contain valid jobs older than ten minutes.

## Task 2 · Deployment and recovery

[The deployment script](scripts/deploy.ps1) validates Compose, builds the containers, starts services and prints their state. PostgreSQL, Redis, Prometheus and Grafana use named volumes in the standard stack. The API bind-mounts source code while the worker uses code copied into its image. Rebuild the worker after code changes.

| Action | Standard stack | Secured stack with the earlier `$t6` arguments |
| --- | --- | --- |
| Check state | `docker compose ps` | `docker compose @t6 ps -a` |
| Inspect recent events locally | `docker compose logs --tail 50 api worker` | `docker compose @t6 logs --tail 50 edge api worker` |
| Stop without discarding data | `docker compose stop` | `docker compose @t6 stop` |

### Deployment evidence

Docker Desktop shows all six containers in the standard `edxsoassignment` project running together. FastAPI accepts requests on port 8000, Redis queues the work, the RQ worker processes jobs and PostgreSQL stores job and credit records. Prometheus and Grafana provide monitoring. The [worker test](docs/security/evidence/worker.txt) separately demonstrates job completion in the secured stack.

![Docker Desktop showing the API, worker, PostgreSQL, Redis, Prometheus and Grafana running in the standard Compose project](docs/evidence/docker-desktop-stack.png)

### Rollback procedure

1. Pause new submissions, record the current revision and preserve the queue, balances and relevant logs. Verify database compatibility with the intended release.
2. Identify a previously tested revision. Use a clean working tree at that revision and the same Compose project name and local configuration so the database and queue remain attached. Keep uncommitted work separate.
3. Rebuild and recreate the API and worker together. For the standard stack use `docker compose up -d --build --force-recreate --no-deps api worker` from the restored source.
4. Check liveness, complete one synthetic job and verify a single charge. Resume traffic only after checking the backlog and error rate.

**Known limitation.** [rollback.ps1](scripts/rollback.ps1) accepts `PreviousImage` but rebuilds the current source. It cannot select an earlier image by itself. A rollback rehearsal and immutable release tags are pending.

## Task 3 · Monitoring and alerting

| Component | Local address | What to check |
| --- | --- | --- |
| Prometheus | [Targets](http://localhost:9090/targets) · [Alerts](http://localhost:9090/alerts) | API and worker scrape status, pending and firing rules |
| Grafana | [Dashboard UI](http://localhost:3000) | Request rate, errors, p95 latency, backlog, failed jobs and worker health |
| API | [Metrics](http://localhost:8000/metrics) | Counters and request-duration histograms |
| Worker | [Metrics](http://localhost:9101/metrics) | RQ collection and worker activity |

In Grafana, configure Prometheus at `http://prometheus:9090` as the default data source and import [the dashboard JSON](monitoring/grafana-dashboard.json). The [scrape configuration](monitoring/prometheus.yml) uses 15-second scrape and evaluation intervals. Follow a request using the response's `X-Request-ID` and the corresponding job ID in the API and worker logs.

| Operational rule | Trigger | First response |
| --- | --- | --- |
| `APIHighErrorRate` | More than 5% HTTP 5xx over two minutes, sustained for one minute | Review recent deployments and correlated errors. |
| `QueueBacklogHigh` | More than ten waiting jobs for two minutes | Compare arrivals, worker count and processing time. |
| `WorkerUnavailable` | Worker scrape target down for one minute | Check the worker process and metrics listener. |
| `GenerationJobFailure` | Failed generation counter increases over two minutes | Verify job state and released credits in PostgreSQL. |

Validate the rule file with `docker compose exec -T prometheus promtool check rules /etc/prometheus/alert-rules.yml`. The local check found four valid rules. Syntax validation does not prove that a rule fired.

**Detection gap.** A browser calling its own localhost can fail before reaching the API. The 5xx alert cannot establish detection of that incident within five minutes. A frontend journey check using the deployed API configuration is still needed. The [monitoring notes](docs/MONITORING.md) also describe RQ subprocess metric visibility and the absence of external notifications.

### Monitoring evidence

**Grafana dashboard.** The 15-minute view shows request rate, error percentage, p95 response time and RQ queue length. The plotted error rate and queue length stay at zero during the visible samples. This window is separate from the k6 measurement below.

![Grafana dashboard showing request rate, errors, p95 latency and queue length](docs/evidence/grafana-dashboard.png)

**Prometheus alert firing.** The critical `WorkerUnavailable` rule requires `up{job="edxso-worker"} == 0` for one minute. Prometheus reported a value of zero for `worker:9101`, with one rule firing and three inactive. This confirms detection of a failed scrape. The capture does not establish the cause or confirm external notification delivery.

![Prometheus showing the critical WorkerUnavailable alert in FIRING state](docs/evidence/worker-unavailable-firing.png)

<details>
<summary>Supporting screenshots of scrape targets, worker metrics and alert rules</summary>

**Scrape targets.** Both endpoints have green health indicators in this separate capture.

![Prometheus target health for edxso-api and edxso-worker](docs/evidence/prometheus-targets.png)

**Worker metrics.** The exporter reports one registered worker, a health value of one and zero queued, started or failed jobs at capture time.

![Worker metrics showing one healthy worker and an empty queue](docs/evidence/worker-metrics.png)

**Loaded rules.** The four rules in the `edxso-alerts` group match the [Prometheus configuration](monitoring/alert-rules.yml).

![Prometheus listing all four operational alert rules](docs/evidence/prometheus-rules.png)

</details>

## Task 4 · Load test

[The k6 scenario](load-tests/generate-load.js) creates a unique idempotency key per iteration. Its two assertions check for HTTP 202 and a returned job ID. It does not poll for completion.

| Metric | [Saved 50-VU sample](load-tests/summary-50vus.json) |
| --- | ---: |
| Peak virtual users | 50 |
| HTTP requests / accepted jobs | 50 / 50 |
| Passed checks / total | 100 / 100 |
| HTTP request failure rate | 0% |
| Submission throughput | 16.20 requests/s |
| Mean / median response | 2,399.56 / 2,403.33 ms |
| p95 / maximum response | 3,017.92 / 3,047.75 ms |

### Load test evidence

**k6 results.** All 50 submissions returned HTTP 202 and a job ID. Those two checks per request account for all 100 passing checks. The table above uses the higher-precision values in the JSON export.

![k6 output showing 50 accepted jobs, 100 passing checks and zero failed HTTP requests](docs/evidence/k6-50-vus.png)

<details>
<summary>Database queue and demo credit snapshot for 51 matching records</summary>

![PostgreSQL showing four completed jobs, one processing and 46 queued, alongside the demo balance](docs/evidence/jobs-and-credits.png)

The query selected every idempotency key beginning with `k6-`. It counted **4 completed + 1 processing + 46 queued = 51 jobs**. This demonstrates a backlog, but the query did not isolate the 50-request run. Its completion rate cannot be derived from these counts.

The account showed 70 available, 470 reserved and 60 spent. The 47 unfinished jobs are consistent with 470 reserved credits at ten per job. The balance covers the entire account.

</details>

**Reproduction constraint.** Fifty fresh submissions require at least 500 available credits. The standard demo seeds 100, enough for ten successful reservations. Use a dedicated, sufficiently funded fictional fixture. The original balance, machine resources, exact k6 version and a run-specific queue time series were not retained with the summary.

For a local comparison run with k6 installed and the fixture ready, use a new output path to preserve the original evidence.

```powershell
k6 run -e BASE_URL=http://127.0.0.1:8000 -e VUS=50 -e ITERATIONS=1 --summary-export=load-tests/comparison.json load-tests/generate-load.js
```

Record queue depth and drain time alongside the run. The existing sample supports no conclusion about the first bottleneck, worker throughput or a before/after improvement. Those require comparable runs with the same initial balance and worker count.

## Task 5 · Fictional incident

A Friday frontend release at 10:05 IST pointed generation requests at localhost. Failures began at 10:20, the first complaint arrived at 12:40 and rollback finished at 14:10. The scenario reports **312 failed attempts**. Determine refunds from actual debits less prior reversals, never from the attempt count alone.

The [incident postmortem](docs/incident-postmortem.md) covers the timeline, contributing factors, detection gap, corrective actions and reconciliation plan. This scenario comes from the assignment and is separate from the local test measurements.

## Task 6 · Application security and IP protection

![Security assessment connecting five assets to threats, controls and measured results](docs/security/diagrams/security-assessment.png)

[Editable SVG](docs/security/diagrams/security-assessment.svg) · [Trust-boundary diagram](docs/security/security-architecture.md) · [Findings register](docs/security/security-findings-register.md)

| Area | Evidence and interpretation |
| --- | --- |
| [Application inventory](docs/security/attack-surface-map.md) | Local service roles, data stores, routes and simulated storage. |
| [Client data](docs/security/frontend-security-assessment.md) | [Recorded response keys](docs/security/evidence/response-fields.txt) omit prompt and credential fields in the sampled successful responses. Browser bundles and error paths remain outside that test. |
| [Identity and ownership](docs/security/authentication-authorization-tests.md) | [SQLite contracts](docs/security/evidence/contracts.txt) show 401 for missing identity and 404 for two non-owner handler lookups. These are direct tests. The live client used its own account. |
| [Database permissions](docs/security/database-security-assessment.md) | [Selected grants](docs/security/evidence/grants.txt) separate job insertion from status updates. Both runtime roles can read multiple accounts. Application queries enforce per-user isolation. No Supabase or physical object store is used. |
| [Gateway](docs/security/edge-security-assessment.md) | [Nginx](task6/edge.conf) restricts routes, methods, request size and rate. The [30-second challenge](task6/secure.py) is single-use and account-bound. Automated clients can still obtain it. No managed WAF or human verification is claimed. |
| [Controlled reads](docs/security/scraping-test-report.md) | [Gateway logs](docs/security/evidence/gateway-log.txt) confirm two rejected reads. This bounded sample measures one route and one client. |

### Before and after

The two in-process runs used fictional credits and a limit setting of three reads per minute. The baseline had no implementation of that limit.

| Control | [Before](docs/security/evidence/before.txt) | [After](docs/security/evidence/after.txt) |
| --- | --- | --- |
| Five rapid reads | 5 successful | 3 successful, 2 rate limited |
| Cache policy | Header absent | `Cache-Control: no-store` |
| Content-type handling | Header absent | `X-Content-Type-Options: nosniff` |

The [live response](docs/security/evidence/live.txt) separately confirms both headers. Keep the standard shared-account demo local. Its API is outside the secured gateway.

## Task 7 · CI checks and incident response

[GitHub Actions](.github/workflows/security.yml) runs on push, pull request and manual dispatch with read-only repository permissions. The workflow builds the backend image and runs application checks in containers with networking disabled.

| Decision | Policy |
| --- | --- |
| Fail the workflow | Tracked private configuration or key filenames, invalid Compose configuration, build failure, incompatible Python packages or failed regression assertions |
| Warn | Unpinned Python dependencies |
| Enforce before merge | Configure the GitHub repository to require the **Release checks** job. The successful run below does not establish that branch protection or automatic deployment is enabled. |

To repeat the application checks against the running standard API image from PowerShell, use the following command. [The test harness](scripts/task6_checks.py) uses SQLite in memory, synthetic identities and a mocked queue.

```powershell
Get-Content -Raw scripts/task6_checks.py | docker compose exec -T api python -B -
```

**Outstanding automation.** Filename restrictions do not inspect credential contents. Package compatibility checks do not establish vulnerability status. Dependency, secret-content and image vulnerability scanning remain open. The four existing Prometheus alerts are operational. Two dedicated security alerts, for example repeated authorization failures and abnormal API volume, remain pending.

### GitHub Actions evidence

**Security checks, run #1.** The **Release checks** job passed in **28 seconds** with **two warnings**. The run checked tracked filenames, validated both Compose definitions, built the backend image, checked Python package compatibility and ran the authentication, ownership, quota and credit tests. The screenshot shows the warning count but the annotation details are collapsed.

![GitHub Actions run 1 showing a successful Release checks job in 28 seconds and two warnings](docs/evidence/github-actions-release-checks.png)

### Incident response runbook

| Phase | Responsible role | Actions and exit condition |
| --- | --- | --- |
| Triage | On-call engineer | Record time, affected stack, release, symptoms and scope. Compare health, request volume, queue depth and credit anomalies. Assign an incident lead. |
| Contain | Platform owner | Pause affected submissions, isolate the faulty release and protect the database and queue. Revoke affected credentials if exposure is confirmed. |
| Preserve evidence | Incident lead | Save timestamps, request and job IDs, redacted logs, dashboard snapshots and release identifiers in restricted storage. Keep private evidence out of Git. |
| Remediate | Application owner | Correct the configuration or code, add a regression assertion and review the fix. Reconcile each affected job against its reservation, charge and refund history. |
| Recover | On-call engineer | Restore the validated release. Check one synthetic job, a duplicate submission and the resulting balance. Resume gradually while watching errors and backlog. |
| Communicate | Incident lead | Share impact, mitigations and next update time with stakeholders. Confirm recovery, document unresolved refunds and assign follow-up actions. |

## Submission notes

- **Data and credentials.** Product names and accounts in the demo are fictional. Keep `.env`, `.task6/local.env`, private keys and raw customer data out of version control. Review logs and screenshots before publishing.
- **AI disclosure.** OpenAI Codex assisted with application policy code, the secured Compose environment, functional tests, local execution, diagrams, GitHub Actions and documentation. The linked logs record tool-assisted results. Independent candidate verification has not been recorded here.
- **Before submission.** Add comparable load evidence, outstanding security automation results and a truthful account of which checks the candidate independently repeated. Confirm that the public repository contains all linked files and that evidence is viewable without credentials.
