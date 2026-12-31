# Local API request controls

The API applies a rolling 60-second window per direct client address across /api/ routes. TASK6_REQUESTS_PER_MINUTE defaults to 120. Each accepted request consumes a slot. Excess requests return HTTP 429 and Retry-After in seconds. Logging and HTTP metrics wrap the policy. Health and metrics remain outside the quota.

The process stores up to 4096 client windows. At capacity new clients may receive 429 until entries expire. Restarts reset counters. Multiple processes have independent budgets. Shared addresses share quota. Existing k6 workloads may now encounter 429. For multiple replicas use a shared limiter and a trusted proxy configuration.

Cache-Control no-store asks caches not to retain API responses. X-Content-Type-Options nosniff directs browsers to honor declared content types. Neither header authorizes data access. Product and prompt field limits are not a transport body-size limit.

This middleware runs after traffic reaches the application. No managed WAF, bot challenge, upstream body-size cap or Cloudflare deployment was configured. A local demo can exercise the policy without publishing the application.
## Secured deployment on port 18000

The paragraph above describes the original middleware. The [separate Nginx gateway](../../task6/edge.conf) adds request filtering ahead of the application. Nginx configuration validation passed.

| Rule | Purpose | Verification |
|---|---|---|
| Route and method allowlist, JSON submission type | Restrict the interface to expected request shapes | Configuration and valid client flow |
| 16 KiB body cap, 10-second body read timeout | Bound individual requests | Configuration only |
| Credits 3/minute with two excess slots, generation 12/minute with three excess slots | Limit repeated reads and writes by address | [Credits burst passed](evidence/edge.txt), write limit not exercised |
| Job and challenge reads share a 2/second zone | Bound polling and challenge issuance | Normal polling passed |
| Frame denial, no-referrer and restrictive content security policy | Restrict browser embedding and resource loading | Frame header checked |
| Authenticated, account-bound challenge with 30-second expiry and atomic Redis consumption | Require a fresh response per submission | [Valid flow passed](evidence/challenge.txt), expiry and reuse not separately tested |

The authenticated challenge requires another request but can be completed by automation. It is not a CAPTCHA. Nginx filters by HTTP metadata and size without managed WAF signatures, reputation feeds or upstream traffic absorption. This localhost deployment uses HTTP. It should not be exposed publicly. The application sees the gateway address, so its second 120/minute limit is shared. Gateway address limits can also group users behind NAT.
