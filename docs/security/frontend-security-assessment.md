# Frontend and configuration

The tracked-file inventory for JS, HTML, TSX, Vue and package.json returned only load-tests/generate-load.js and load-tests/generate-loadtests.js. Those are load-test files. No standalone web bundle was identified in that inventory. Browser network behavior and separately deployed clients remain unverified.

A browser can display public settings such as the API base URL. Internal service names and prompt templates may reveal implementation details. Database passwords and bearer tokens grant access and belong exclusively in server-side configuration. Treat any content delivered to a browser as readable by that client.

Git reported .env ignored by line 1 of .gitignore and absent from tracked files. This check covers that path only. It does not certify the repository history. No credentials are included in the evidence.
## Network evidence

The [synthetic client](../../scripts/task6_local.py) checked JSON keys against expected response shapes over loopback HTTP. [Field-only output](evidence/response-fields.txt) shows generation retries and status responses contained job ID, status, product name, attempt count, result URI and error field. Credits contained three counters. The challenge and expiry are per-request data. The evidence omits the challenge value and authorization header.

The successful responses sampled did not include a prompt field, token mapping, database URL or worker configuration. Field-name checks cannot certify arbitrary values or error branches. The k6 script uses a fictional product prompt and supplies an idempotency key. The ten-credit rule is implemented in backend/app/main.py. Keep privileged prompt templates server-side. No browser traffic recording or historical secret scan was performed.
