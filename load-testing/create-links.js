// k6 script: create some links first, so we have real short codes to hit.
// Run:  k6 run --vus 5 --iterations 50 load-testing/create-links.js
// Output codes are printed; copy a few into redirect-test.js, or use summary.
import http from "k6/http";
import { check } from "k6";

const BASE = __ENV.BASE_URL || "http://localhost:8000";

export default function () {
  const res = http.post(
    `${BASE}/shorten`,
    JSON.stringify({ long_url: `https://example.com/page/${Math.random()}` }),
    { headers: { "Content-Type": "application/json" } }
  );
  check(res, { "created (201)": (r) => r.status === 201 });
}
