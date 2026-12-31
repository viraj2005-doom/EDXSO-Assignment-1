# Task 6 | Application security and IP protection

**Scope.** The secured demonstration runs at http://127.0.0.1:18000 using [a dedicated Compose project](../../compose.task6.yaml). The original six-service demo on port 8000 remains separate and supports shared-account clients. Its data and monitoring are outside these deployment results. Do not present port 8000 as protected by this gateway.

~~~mermaid
flowchart LR
    C[Local synthetic client] -->|Loopback HTTP 18000| G
    subgraph front[Gateway network]
      G[Nginx] -->|Allowed requests| A[FastAPI]
    end
    subgraph data[Internal data network]
      P[(PostgreSQL)]
      R[(Redis)]
      W[RQ worker]
      M[One-time migration] -->|Schema and grants| P
      R -->|Generation job| W
      W -->|Settle balance| P
    end
    A -->|Reserve credits| P
    A -->|Challenge and queue| R
~~~

The API joins both networks. The worker and migration service have no gateway port. The client supplies a bearer credential. The API derives the account and checks job ownership. The gateway limits requests before FastAPI parses application data. PostgreSQL roles limit which operations each service may perform.

## Visual security assessment

![Five assets, their threats, controls and measured results](diagrams/security-assessment.png)

[Editable diagram](diagrams/security-assessment.svg) | [Gateway](evidence/edge.txt) | [Job ownership](evidence/contracts.txt) | [Database grants](evidence/grants.txt) | [Credit settlement](evidence/worker.txt) | [Before](evidence/before.txt) | [After](evidence/after.txt)

## Requirement checklist

| Objective | Result and evidence |
|---|---|
| 1. Inventory | [Documented local components and client routes](attack-surface-map.md). External reachability unassessed. |
| 2. Frontend and network | [Tracked file inventory and synthetic response fields](frontend-security-assessment.md). No separate web bundle identified. Browser capture pending. |
| 3. Identity | [Local policy checks and authenticated job](authentication-authorization-tests.md) passed. Privileged UI and live cross-account checks not performed. |
| 4. Database and storage | [Selected effective grants](database-security-assessment.md) verified for two runtime roles. Supabase and physical video objects do not apply to this demo. |
| 5. Edge | [Nginx rules and single-use challenge](edge-security-assessment.md) deployed. No managed WAF or human verification. |
| 6. Bulk access | [Five live synthetic reads](scraping-test-report.md) showed edge enforcement. No bulk content collection. |
| 7. Register | [Evidence register](security-findings-register.md) includes suggested owners and retest status. |

## Reproduce in PowerShell

Run from the project root. The test used the existing local edxsoassignment-api:latest image with read-only source mounts. On a fresh machine, build the backend image first with the Compose build command for api. Keep the generated local configuration private. It is required to reopen the same database volume.

~~~powershell
python scripts/task6_local.py init
docker compose --env-file .task6/local.env -f compose.task6.yaml up -d --wait
python scripts/task6_local.py job
~~~

The job check uses a stable idempotency key and assumes the dedicated fixture began with 100 credits and has no other spend. The worker simulates 30-90 seconds of work. Allow the credits limit to refill for 60 seconds before the independent quota check. To stop this project while retaining its database, use the same Compose flags with stop. The original project is independent.

## Interview summary

I kept the original demo intact and deployed a second instance with mandatory user identity and separate database roles. The worker settled one ten-credit job despite duplicate submissions. The gateway rejected the fourth and fifth reads in a small controlled sample. The log shows which layer rejected them. The ownership checks used local fixtures, so they establish handler behavior only.

The visual summarizes test output. It is not a screenshot. See Assignment 1, pages 3-4, for the visual evidence requirements. It does not certify the original stack, repository history, third-party systems or production readiness.

