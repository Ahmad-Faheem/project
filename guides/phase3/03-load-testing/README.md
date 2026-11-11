# Phase 3 — Part C: Load Testing (k6)

Scaling ka faida sirf tab pata chalta hai jab tum traffic daal kar **maapo**. k6 ek tool hai
jo hazaron virtual users (VUs) bana kar tumhari API par load daalta hai aur latency/error
rate batata hai. "Lagta hai tez hai" ki jagah "p95 = 40ms" — numbers.

---

## Step 1 — Concepts

- **VU (Virtual User)** = ek simulated user jo loop mein requests bhejta hai
- **Throughput** = requests/second (RPS) jo server handle kar le
- **Latency** = ek request ka time; **p95** = 95% requests isse tez (average se behtar metric)
- **Error rate** = kitni requests fail — load barhne par yeh pehle bigadta hai
- **Threshold** = pass/fail limit (jaise p95 < 200ms); CI mein bhi laga sakte ho
- **Stages** = load ka shape — ramp up, hold, spike, ramp down

---

## Step 2 — k6 install

- Windows: `choco install k6`  (ya k6.io se installer)
- Check: `k6 version`

---

## Step 3 — Scripts (`load-testing/`)

- `create-links.js` — pehle kuch links banata hai (taake hit karne ko codes hon)
- `redirect-test.js` — redirect (hot read path) par load, stages ke saath

Scripts mein ahem:
- `redirects: 0` — k6 hamare server ko maape, aage Google tak na jaye
- `thresholds` — p95 < 200ms, errors < 1%
- `stages` — 50 VUs → 200 VUs spike → ramp down

---

## Step 4 — Chalao

```bash
# 1) stack chalao (scaled + redis)
docker compose up --build --scale app=3

# 2) kuch links banao
k6 run --vus 5 --iterations 50 load-testing/create-links.js

# 3) ek asli code le kar (shorten kar ke) redirect load test
k6 run -e CODE=YOURCODE load-testing/redirect-test.js
```
k6 ke output mein dekho: `http_req_duration` (avg, p95), `http_req_failed`, `iterations/s`.
Thresholds pass/fail bhi dikhta hai.

---

## Step 5 — Asli experiments (yahan seekha jata hai)

1. **Cache on vs off:** `REDIS_URL` khali kar ke ek run, phir set kar ke doosra. p95 girti hai?
   `/stats` par hit_ratio dekho. (Cache ka faida numbers mein.)
2. **Scale 1 vs 3:** `--scale app=1` par run, phir `--scale app=3`. RPS barha? errors kam hue?
3. **Breaking point:** VUs barhate jao (300, 500...) jab tak errors ya p95 phat na jaye — yahi
   tumhari current capacity hai. Yeh jaanna capacity planning kehlata hai.

Har run ke numbers likh lo (chhoti table) — yahi asli "performance engineering" hai.

---

## Verification checklist

- [ ] `k6 version` chalta hai
- [ ] create-links se links ban jate hain (201)
- [ ] redirect-test chalta hai, p95 aur error rate dikhte hain
- [ ] cache on karne par p95 kam, hit_ratio upar
- [ ] scale barhane par throughput upar

---

## Exercises

1. Cache off vs on — dono k6 runs ke p95 aur hit_ratio ek table mein likho.
2. `--scale app=1` vs `3` — RPS aur error rate compare karo.
3. VUs barha kar apni app ka breaking point dhoondo. Pehle kya tuta — latency ya errors?
4. `redirect-test.js` ke threshold ko `p(95)<50` karo. Pass hua? Na hua to kyun?
5. Apne alfaaz: p95 average se behtar metric kyun? throughput aur latency ka rishta?

Yeh chal jaye to Phase 3 mukammal. Phase 4 (message queue + workers + analytics DB) agla —
jahan har click ka data bina DB ko maare save hoga.
