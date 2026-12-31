# Task 6 | Local application inventory

Scope is the application workflow in the working tree. This is a partial inventory, not an exposure assessment.

| Component | Responsibility | Source |
|---|---|---|
| Local client | Submits a product name, prompt and idempotency key, then polls for a result | backend/app/main.py |
| FastAPI | Validates fields, resolves the account, reserves credits and records the job | backend/app/main.py, api_policy.py |
| PostgreSQL | Stores users, balances, prompts and job state | backend/app/models.py |
| Redis and RQ | Pass job and request identifiers to the worker | backend/app/queue.py, main.py |
| Worker | Simulates generation and settles credits | backend/worker/tasks.py |
| Prometheus and Grafana | Collect and display operational metrics | docker-compose.yaml, docs/MONITORING.md |

The local API responded at 127.0.0.1:8000. Compose reported api, worker, postgres, redis, prometheus and grafana running. No public domain or external provider was verified. See the [trust boundaries](security-architecture.md). Public reachability and privileged interfaces remain unassessed.
## Secured deployment contract

The separate [Task 6 configuration](../../compose.task6.yaml) publishes only the Nginx listener at 127.0.0.1:18000. It uses no hosted domain. The [gateway configuration](../../task6/edge.conf) defines the following client interface.

| Method | Route | Intended use |
|---|---|---|
| GET | /health | Service readiness signal, no user data |
| GET | /api/challenge | Authenticated, short-lived generation challenge |
| POST | /api/generate | Authenticated submission with fresh challenge and idempotency key |
| GET | /api/jobs/{job_id} | Authenticated account's own job |
| GET | /api/demo/credits | Authenticated account's own balance |

The gateway returns 404 for other locations by configuration. Documentation, schema and metrics are outside its route list. No privileged user role is defined in this interface. The migration owner, API and worker are infrastructure identities. The API writes job data to PostgreSQL and queues work in Redis. Redis also stores temporary challenge state. The worker returns a simulated URI. No external generation provider, real file upload or object store is part of this workflow. The original project's monitoring services are not part of this stack.
