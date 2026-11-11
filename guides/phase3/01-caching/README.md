# Phase 3 — Part A: Caching (Redis)

Link shortener ka asli sach: ek link **ek baar** banta hai, lekin **lakhon baar** click hota
hai. Har click par Postgres se poochhna fazool hai — DB thak jata hai. Hal: hot mappings
(`short_code → long_url`) ko **Redis** (in-memory, microsecond reads) mein rakho.

---

## Step 1 — Concepts

- **Cache** = tez, temporary storage jo aksar maangi jane wali cheez paas rakhti hai
- **Redis** = in-memory key-value store (RAM mein, is liye bohat tez; Postgres disk par)
- **Cache-aside pattern** (hum yahi use karte hain):
  1. pehle Redis dekho
  2. **HIT** → mil gaya, DB ko haath hi nahi lagaya
  3. **MISS** → DB se parho, phir Redis mein daal do (TTL ke saath) — agli baar HIT
- **TTL (Time To Live)** = entry kitni der zinda rahe; memory aur staleness ko bound karta hai
- **Hit ratio** = hits ÷ (hits + misses) — jitna zyada, utna DB bacha
- **Eviction policy** = memory bhar jaye to kya hatao; `allkeys-lru` = sab se kam use hui pehle

---

## Step 2 — Golden rule: cache kabhi single point of failure na bane

- Redis down ho jaye to app phir bhi chale (bas DB se parhe)
- Hamara `app/cache.py` har Redis error par **chup-chaap miss** treat karta hai
- Isi liye `REDIS_URL` khali ho to caching off, app normal — koi crash nahi
- Test `test_redirect_works_without_cache` yahi sabit karta hai

---

## Step 3 — Code kaise kaam karta hai (`app/cache.py` + `main.py`)

- `cache_get(code)` → Redis se `link:<code>` parho (None agar miss/off/error)
- `cache_set(code, url)` → `setex` se TTL ke saath daalo
- `main.py` ka `redirect()`:
  - pehle `cache_get` → mila to seedha 307
  - na mila to DB se, phir `cache_set`, phir 307
- `get_cache()` connection ek dafa banata hai (reuse), timeout 1s (Redis slow ho to atak na jaye)

---

## Step 4 — Chalao (Redis ke saath)

`docker-compose.yml` mein ab `redis` service hai; app ko `REDIS_URL=redis://redis:6379/0` milta hai.

```bash
docker compose up --build
```
- Ek link shorten karo, uska code lo.
- Usi code ko kai baar hit karo (browser refresh ya curl loop).
- `http://localhost:8000/stats` kholo — `hits`, `misses`, `hit_ratio` barhte dikhenge.

Redis ke andar jhaank kar dekho:
```bash
docker compose exec redis redis-cli
> KEYS link:*
> GET link:YOURCODE
> TTL link:YOURCODE
```

---

## Step 5 — Cache hit ka asar dekho (experiment)

- **Run 1 (bina cache):** app env mein `REDIS_URL=` khali karo, restart. Redirect sirf DB se.
- **Run 2 (cache on):** `REDIS_URL` set, restart. Pehla hit miss (DB), baaqi hits Redis se.
- `/stats` par hit_ratio 0.9+ pohanchega. Load testing (Part C) mein p95 latency girti dikhegi.

---

## Verification checklist

- [ ] Redis container chal raha (`docker compose ps`)
- [ ] ek code baar-baar hit karne par `/stats` mein hits barhte hain
- [ ] `redis-cli KEYS link:*` mein cached codes dikhte hain, TTL lagta hai
- [ ] `REDIS_URL=` khali kar ke bhi redirect kaam karta hai (graceful degradation)

---

## Exercises

1. Ek code 10 baar hit karo. `/stats` par hits/misses kya? Pehli hit miss kyun thi?
2. `redis-cli` mein `DEL link:YOURCODE` karo, phir wahi code hit karo. Miss hua? Phir HIT? Kyun?
3. `cache.py` mein `CACHE_TTL_SECONDS` 10 sec karo, ek code cache karo, 11 sec baad `TTL` dekho.
4. Redis container band karo (`docker compose stop redis`), phir redirect try karo. Chala? Kyun?
5. Apne alfaaz: cache-aside ke 3 steps, aur "cache stampede" kya ho sakta hai (socho).

Jab `/stats` par hits barhte dikh jayen, `02-load-balancing` par jao.
