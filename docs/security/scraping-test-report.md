# Controlled rate-limit verification

Five sequential in-process requests read fictional credits from SQLite through the FastAPI ASGI interface. The test process set the quota to three per minute for both runs. The baseline code did not implement that setting. No external network traffic or live data extraction was involved.

| Evidence | Total | HTTP 200 | HTTP 429 | Median elapsed |
|---|---:|---:|---:|---:|
| [Before](evidence/before.txt) | 5 | 5 | 0 | 2.28 ms |
| [After](evidence/after.txt) | 5 | 3 | 2 | 4.18 ms |

The fourth and fifth requests received 429. The check also asserted positive Retry-After and both response headers. These timings include application processing only. Five samples cannot establish throughput or production latency. This is a quota regression test. A live scraping exercise was not performed.

To repeat the updated functional check from the project root in PowerShell with the API running, use

~~~powershell
Get-Content -Raw scripts/task6_checks.py | docker compose exec -T api python -B -
~~~

The baseline file was captured before the policy was added. The baseline flag skips assertions and does not restore earlier code.
## Live gateway follow-up

A separate test ran against the fictional account on the secured loopback deployment. The [client output](evidence/edge.txt) records five consecutive HTTP reads. The [Nginx log](evidence/gateway-log.txt) independently records two REJECTED decisions.

| Read | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| HTTP status | 200 | 200 | 200 | 429 | 429 |
| Elapsed ms | 178.38 | 31.55 | 45.80 | 55.13 | 15.52 |

Three reads succeeded and two were rate limited. Median client time was 45.80 ms. The gateway admitted a short burst and rejected further immediate reads. No jobs or credits were consumed by the reads. This shows mitigation of rapid repeated requests to a single resource. It cannot establish protection against distributed collection, long-duration extraction or collection across other routes.

For an independent repeat on the running secured stack, allow 60 seconds with no credits reads and run `python scripts/task6_local.py quota` once. The test has exactly five requests and records response metadata only.
