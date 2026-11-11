# load-testing/

k6 scripts to generate traffic and measure TraceLink under load.

Install k6: https://k6.io/docs/get-started/installation/  (or `choco install k6` on Windows)

## Workflow
1. Start the stack:  `docker compose up --build --scale app=3`
2. Create links:     `k6 run --vus 5 --iterations 50 load-testing/create-links.js`
3. Pick a real code (shorten one by hand to get it) and load-test the redirect:
   `k6 run -e CODE=YOURCODE load-testing/redirect-test.js`

## The experiment that teaches caching
- Run once with `REDIS_URL=` (empty) in the app env  -> all reads hit Postgres.
- Run again with Redis enabled                        -> watch p95 latency drop
  and Postgres CPU fall. Check hit ratio at `/stats`.

Read the numbers k6 prints: http_req_duration (p95), http_req_failed, iterations/s.
