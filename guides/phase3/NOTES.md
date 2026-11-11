# TraceLink — Phase 3 Notes (Flow: Cache → Scale → Measure)

Same style: heading → crisp points → chhoti wajah.
Phase 3 ka maqsad: read-heavy traffic sambhalna — cache + load balancing + load testing.

---

## 1. Kyun (problem)

- Link 1 baar banta, lakhon baar click — read-heavy
- Har click par Postgres = DB thak jata
- Ek app instance ki CPU/RAM ki limit

---

## 2. Caching — Concepts

- Cache = tez temporary storage (aksar maangi cheez paas)
- Redis = in-memory key-value (RAM, is liye tez; Postgres disk par)
- Cache-aside = Redis dekho → HIT use karo / MISS par DB phir Redis mein daalo
- TTL = entry ki umar (memory + staleness bound)
- Hit ratio = hits ÷ (hits+misses) — zyada = DB bacha
- Eviction `allkeys-lru` = memory full par least-recently-used hatao

---

## 3. Caching — Golden rule

- Cache kabhi single point of failure na bane
- Redis down → app phir bhi chale (DB se)
- `REDIS_URL` khali = caching off, app normal
- Har Redis error = chup-chaap miss (crash nahi)

---

## 4. Caching — Code

- `cache.py`: `cache_get` (miss par None), `cache_set` (`setex` TTL ke saath)
- `main.py redirect()`: pehle cache, miss par DB + cache_set, phir 307
- connection reuse + 1s timeout (Redis slow ho to atke na)
- `/stats` route = hits/misses/hit_ratio dekho

---

## 5. Load Balancing — Concepts

- Vertical scaling = bari machine (mehenga, limit)
- Horizontal scaling = kai chhote instances (sasta, scalable) ← hum yeh
- Stateless service = app local kuch na rakhe (sab DB/Redis) → koi bhi instance koi bhi request
- Load balancer = traffic baantne wala (Nginx)
- Algorithms: round-robin / least_conn (hum) / ip_hash (sticky)
- upstream = backend instances ka group; keepalive = connection reuse

---

## 6. Load Balancing — Setup

- `docker compose up --scale app=3` = 3 app containers
- Docker DNS "app" ko sab IPs par resolve kare; Nginx `least_conn` se baante
- Sirf Nginx host par expose, app containers andar
- Ek container band ho to Nginx baaqi par bheje = high availability
- Prod: host Nginx (SSL) → container lb → app replicas → db/redis

---

## 7. Load Testing — Concepts

- VU = simulated user (loop mein requests)
- Throughput = requests/sec (RPS)
- Latency = request time; p95 = 95% isse tez (average se behtar)
- Error rate = load barhne par pehle bigadta
- Threshold = pass/fail limit (p95 < 200ms)
- Stages = load ka shape (ramp/hold/spike)

---

## 8. Load Testing — Kaam

- k6 install, `k6 version`
- `create-links.js` = links banao; `redirect-test.js` = hot path par load
- `redirects: 0` = hamara server maapo, aage na jao
- Output: http_req_duration (p95), http_req_failed, iterations/s

---

## 9. Experiments (yahan seekha jata)

- Cache off vs on → p95 girti, hit_ratio upar
- scale 1 vs 3 → RPS upar, errors kam
- VUs barha kar breaking point → current capacity

---

## 10. Flow (ek nazar mein)

```
Redis add ──> cache-aside redirect ──> /stats se hit ratio dekho
     │
     └─> app ko stateless rakho ──> --scale app=3 ──> Nginx load-balance (least_conn)
                │                                          │
          koi bhi instance = same jawab            ek instance gire to baaqi chalein
                │
                └─> k6 load test ──> cache on/off aur scale 1/3 ke numbers compare
                                          │
                                   p95, RPS, error rate = asli proof
```

---

## 11. Golden Rules

- Cache single point of failure na bane — Redis gire to DB se chale
- Stateless app — warna load balancing toote
- "Tez lagta hai" nahi — k6 se maapo (p95, RPS)
- Eviction + TTL set karo — Redis memory bound
- Sirf load balancer expose, app instances andar

---

## 12. Aage kya

- Phase 4 — Message queue + workers + analytics DB (har click ka data bina DB maare)
- Phase 5 — Terraform (IaC) + rate limiting + Prometheus/Grafana
