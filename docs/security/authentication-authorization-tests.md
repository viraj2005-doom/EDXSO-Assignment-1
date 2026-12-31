# Authentication and record ownership

The original port 8000 demo defaults to user 1 without configuration. The [secured entry point](../../task6/secure.py) requires a token mapping at startup. The two synthetic users have separate generated bearer tokens. Identity comes from the server mapping, never from a submitted account number. Treat local bearer tokens as secrets. Use TLS and managed identities before any remote deployment.

| Check | Evidence | Outcome |
|---|---|---|
| No identity supplied to dependency | [Unit output](evidence/contracts.txt) | 401 |
| Two users, one key per account | [SQLite and mocked queue](evidence/contracts.txt) | Two jobs, one reservation each |
| Two accounts and two synthetic records | [Direct handler assertions](evidence/contracts.txt) | Both owner matches returned records. Both non-owner combinations returned 404. |
| Credit ownership | [Distinct fixture balances](evidence/contracts.txt) | Each account received its own expected total |
| Authenticated generation through Nginx | [Job run](evidence/worker.txt) | Duplicate key returned same ID. PostgreSQL settled 10 once. |
| Fresh challenge on each retry | [Challenge run](evidence/challenge.txt) | Two challenge responses and two accepted duplicate submissions |

The local handler matrix calls Python functions in an in-memory SQLite fixture. It does not establish live HTTP denial behavior. The deployed client only used its own account. No privileged user function was identified in the configured API contract. Infrastructure administration was outside this test.

The first live client invocation submitted a job before a printing error interrupted the script. The corrected run reused the key. The worker completed before the challenge was added. Subsequent challenge runs retrieved that same job, so they verify authenticated retries, not a second worker execution.
