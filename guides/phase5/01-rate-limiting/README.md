# Phase 5 — Part A: Rate Limiting (Redis sliding window)

Phase 1 mein Nginx `limit_req` lagaya tha — theek, lekin wo per-Nginx aur motay hisaab se.
Ab kai app instances hain; humein ek **shared, exact** limit chahiye jo sab instances ke beech
ek client ko count kare. Shared memory = Redis.

---

## Step 1 — Concepts

- **Rate limiting** = ek client ko ek time-window mein itni hi requests do, zyada par 429
- **Kyun** — brute-force, spam, scraping, aur ek banda sab ke liye server na choke kar de
- **429 Too Many Requests** = standard status; `Retry-After` header batata kab dobara aaye
- **Fixed window vs sliding window:**
  - fixed = har minute reset (boundary par burst ki kharabi — 59s aur 61s par double)
  - sliding = hamesha "pichle 60s" dekho (burst nahi) ← hum yeh use karte hain
- **Distributed limit** = sab app instances ek hi Redis count share karein (per-instance nahi)
- **Fail open vs fail closed** — Redis down ho to: open = allow (availability), closed = block.
  URL shortener mein hum **fail open** (ek request zyada theek hai, site band hona nahi)

---

## Step 2 — Algorithm (`app/ratelimit.py`)

Per client ek Redis **sorted set** (timestamps):
1. `ZREMRANGEBYSCORE` — window se purane timestamps hatao
2. `ZCARD` — bachay hue count karo
3. count >= limit → 429
4. warna `ZADD now` (yeh request record) + `EXPIRE` (idle key khud saaf)

Sab ek Redis **pipeline** mein (ek round-trip, atomic-ish). Client ID = asli IP
(`X-Forwarded-For`, Phase 1 se). Limit: 30 requests / 60s `/shorten` par.

---

## Step 3 — Kahan laga hai

- Sirf `POST /shorten` par (`dependencies=[Depends(rate_limit)]`) — yeh "write" mehenga hai
- Redirect par nahi (woh cache se sasta; use khula rakha, traffic chahiye)
- 429 par `tracelink_rate_limited_total` metric barhta (Part B mein Grafana par dikhega)

---

## Step 4 — Test karo

```bash
docker compose up --build
# 35 baar shorten maaro (limit 30/min):
for i in $(seq 1 35); do \
  curl -s -o /dev/null -w "%{http_code} " \
  -X POST localhost:8000/shorten -H "Content-Type: application/json" \
  -d '{"long_url":"https://x.com"}'; done; echo
```
Pehli ~30 par `201`, phir `429` aane lagega. Redis mein dekho:
```bash
docker compose exec redis redis-cli
> ZCARD ratelimit:YOUR_IP
> TTL ratelimit:YOUR_IP
```

---

## Verification checklist

- [ ] limit cross karne par 429 + `Retry-After` header
- [ ] 60s baad dobara allow
- [ ] 2 app instances ke beech limit shared (dono par bhejo, phir bhi total count)
- [ ] Redis band → requests allow (fail open), app crash nahi

---

## Exercises

1. `MAX_REQUESTS=5` karo, 10 requests bhejo. Kitni 201, kitni 429?
2. `--scale app=3` par alag-alag instance hit karo (Nginx round-robin). Limit phir bhi shared?
   (Isi liye Redis, per-instance counter nahi.)
3. Fixed window ka burst problem socho: 30/min fixed mein 0:59 par 30 + 1:01 par 30 = 60 in 2s.
   Sliding window yeh kaise rokta hai?
4. Apne alfaaz: fail open vs fail closed — URL shortener ke liye kaun sa aur kyun?

Jab 429 aata dikh jaye, `02-observability` par jao.
