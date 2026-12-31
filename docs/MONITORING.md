# Monitoring and Observability

## 1. Overview

The application uses Prometheus and Grafana to monitor API performance, background job processing, queue activity, and worker health.

The monitoring implementation is integrated with the existing FastAPI, Redis, RQ, and PostgreSQL architecture.

## 2. Monitoring Architecture

The monitoring architecture consists of:

- **FastAPI:** Exposes API metrics through `/metrics`.
- **RQ Worker:** Exposes queue and worker metrics through port `9101`.
- **Prometheus:** Scrapes and stores application metrics.
- **Grafana:** Visualizes collected metrics through a monitoring dashboard.

### Data Flow

FastAPI and the RQ worker expose metrics to Prometheus. Prometheus periodically collects these metrics, while Grafana queries Prometheus to display application health and performance.

## 3. Metrics Monitored

| Metric | Purpose |
|---|---|
| `http_requests_total` | Tracks total API requests. |
| `http_request_duration_seconds` | Measures API response duration. |
| `rq_queue_jobs` | Tracks waiting jobs. |
| `rq_started_jobs` | Tracks currently processing jobs. |
| `rq_failed_jobs` | Tracks jobs in the failed registry. |
| `rq_worker_count` | Tracks active registered workers. |
| `rq_worker_health` | Indicates whether worker metric collection is healthy. |
| `generation_jobs_total` | Counts completed and failed generation jobs. |
| `generation_job_duration_seconds` | Measures background job execution duration. |

## 4. Structured Logging

The API and worker use structured JSON logging.

Log records include relevant fields such as:

- Timestamp
- Log level
- Service name
- Message
- Request ID
- Job ID
- HTTP method and path
- Status and duration, where applicable
- Error details when available

Request IDs are propagated from API requests to background jobs to support request tracing across services.

## 5. Monitoring Dashboard

Grafana provides panels for:

- API request rate
- API error rate
- API p95 response time
- Generation queue length
- Background generation failures
- Worker availability and health

Grafana uses Prometheus as its data source.

## 6. Deployment and Access

The monitoring stack is deployed using Docker Compose.

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`
- API metrics: `http://localhost:8000/metrics`
- Worker metrics: `http://localhost:9101/metrics`

## 7. Verification

The following checks were performed:

- Prometheus API and worker targets were observed as UP.
- Worker metrics endpoint returned HTTP 200.
- Grafana was connected to Prometheus.
- Dashboard panels were created.
- Structured JSON logs were verified with matching request IDs and job IDs.

The generation failure counter was registered but did not expose an observed counter sample during failure simulation. Consequently, the generation failure alert still requires further verification.

## 8. Known Limitations

- The generation failure counter currently requires a shared-state or multiprocess-safe implementation to reliably expose job outcomes from RQ execution processes.
- Alert notification delivery has not been configured through an external notification service.
- The environment is a local demonstration setup, not a production deployment.

