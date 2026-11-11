// k6 load test for the READ path (the hot path of a link shortener).
//
// Stages ramp virtual users (VUs) up and down so you can watch latency and
// error rate change under load. Compare two runs:
//   1) REDIS_URL empty  -> every hit goes to Postgres
//   2) REDIS_URL set    -> most hits served from Redis (watch p95 drop)
//
// Run:  k6 run -e CODE=abc1234 load-testing/redirect-test.js
import http from "k6/http";
import { check } from "k6";

const BASE = __ENV.BASE_URL || "http://localhost:8000";
const CODE = __ENV.CODE || "abc1234";   // a real short_code you created

export const options = {
  stages: [
    { duration: "15s", target: 50 },    // ramp up to 50 VUs
    { duration: "30s", target: 50 },    // hold
    { duration: "15s", target: 200 },   // spike
    { duration: "30s", target: 200 },   // hold the spike
    { duration: "10s", target: 0 },     // ramp down
  ],
  thresholds: {
    http_req_duration: ["p(95)<200"],   // 95% of requests under 200ms
    http_req_failed: ["rate<0.01"],     // less than 1% errors
  },
};

export default function () {
  // redirects=0 so k6 measures OUR server, not the final destination.
  const res = http.get(`${BASE}/${CODE}`, { redirects: 0 });
  check(res, { "redirect (307)": (r) => r.status === 307 });
}
