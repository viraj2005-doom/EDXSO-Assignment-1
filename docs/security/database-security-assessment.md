# PostgreSQL and storage

The users table holds balances. generation_jobs.user_id references users.id. The unique pair (user_id, idempotency_key) scopes retries to an account. A foreign key preserves a relationship. Application queries still need to restrict reads to the current user.

The API lifespan calls create_all and seeds a demo user. A least-privilege design separates schema setup from routine operation. Use a migration owner for schema changes and grant runtime roles only the reads and writes required for jobs and balances. Verify effective grants before changing startup behavior.

Supabase-specific policy management is not applicable to this Compose deployment. Native PostgreSQL row-level security could enforce account restrictions independently when a trusted transaction-scoped identity is available. Actual grants, role ownership, network restrictions and row policies were not verified or changed.

The worker assigns a demo://generated/ URI. That string does not demonstrate a stored video or public download. Real object storage would require private objects and an ownership check before issuing short-lived download access.
## Separate secured deployment

The original-stack limitations above still apply to port 8000. In the Task 6 database, the [bootstrap service](../../task6/bootstrap.py) creates tables and two fictional accounts before the API starts. SQLAlchemy's startup existence check sees the pre-created schema. The API has no schema creation grant. The migration service exits after setup.

| Effective permission | API | Worker |
|---|---|---|
| Superuser, create DB, create role, bypass RLS, create in public schema | No | No |
| Delete users or jobs | No | No |
| Insert jobs | Yes | No |
| Update job status | No | Yes |
| Update job owner or account email | No | No |

[PostgreSQL grant assertions](evidence/grants.txt) validate the rows above. Both services have table reads and can update balance columns. The API can record the queue identifier. The worker updates processing and settlement fields. [Worker evidence](evidence/worker.txt) confirms that the normal transaction succeeded.

These roles separate service responsibilities. Both can read multiple accounts. Per-user filtering remains application-level. Native PostgreSQL row policies were not introduced. No public object exists for a storage-access test.
