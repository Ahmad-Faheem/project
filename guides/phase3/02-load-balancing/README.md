# Phase 3 — Part B: Load Balancing (Nginx)

Ek app container ki ek limit hai — ek hi machine ke CPU/RAM. Jab traffic barhe, do rasta:
**vertical scaling** (bari machine — mehenga, ek limit) ya **horizontal scaling** (zyada
chhote instances — sasta, lagbhag unlimited). Hum horizontal karte hain: kai app containers,
aage Nginx jo traffic baant de.

---

## Step 1 — Concepts

- **Horizontal scaling** = ek jaise kai instances chalao, load baant do
- **Stateless service** = app apni koi memory local na rakhe (sab Postgres/Redis mein) →
  isi liye koi bhi request koi bhi instance handle kar sakta hai
- **Load balancer** = traffic ko instances mein taqseem karta hai (yahan Nginx)
- **Algorithms:**
  - round-robin — baari baari
  - least_conn — jis instance par sab se kam active connections (hum yahi use karte hain)
  - ip_hash — ek client hamesha ek instance (sticky) — tab chahiye jab state local ho
- **upstream** = Nginx mein backend instances ka group
- **keepalive** = upstream connections reuse — har request par naya TCP na banana (tez)

---

## Step 2 — TraceLink stateless kyun hai (yeh bunyaad hai)

- Short code aur data Postgres mein, cache Redis mein — app container mein kuch nahi
- Is liye 3 app containers bilkul barabar hain; kisi ko bhi request do, same jawab
- **Agar app session local rakhta** to load balancing todta — isi liye Phase 1 mein JWT
  cookie wali baat, aur stateless design ahem tha

---

## Step 3 — Setup (`docker-compose.yml` + `loadbalancer.conf`)

Ab compose mein ek `nginx` service hai jo host ko expose hoti hai; app containers sirf andar.

```bash
docker compose up --build --scale app=3
```
- `--scale app=3` → teen identical app containers.
- Docker ka internal DNS "app" naam ko teeno ke IPs par resolve karta hai.
- `deploy/nginx/loadbalancer.conf` ka `upstream` + `least_conn` un sab mein baant deta hai.
- Browser `localhost:8000` → Nginx → kisi ek app container.

Dekho kaun sa container jawab de raha:
```bash
docker compose logs -f app        # teeno ke logs, requests alag-alag container par
docker compose ps                 # app-1, app-2, app-3 chalte dikhenge
```

---

## Step 4 — Load balancing hoti hui dekho

- Kai requests bhejo: `for i in $(seq 1 20); do curl -s localhost:8000/health; done`
- `docker compose logs app` mein requests mukhtalif container IDs par bategin.
- Ek container band karo (`docker compose stop <app-container>`) — Nginx baaqi do par bhej deta
  hai, site chalti rehti hai. Yeh **high availability** hai.

---

## Step 5 — Production shakl (`docker-compose.prod.yml`)

- Server par: host Nginx (SSL) → container `lb` (Nginx) → kai `app` replicas → Postgres/Redis.
- App replicas ko `--scale app=N` se barhao.
- Host Nginx wahi Phase 1/2 wala, bas ab `127.0.0.1:8000` par chal rahe `lb` ko proxy karta hai.

---

## Verification checklist

- [ ] `--scale app=3` par 3 app containers (`docker compose ps`)
- [ ] requests teeno par distribute hoti hain (logs)
- [ ] ek app container band karne par site chalti rehti hai
- [ ] sirf Nginx host par expose, app containers nahi

---

## Exercises

1. `--scale app=3` chala kar 30 requests bhejo. Logs mein kitne alag container IDs?
2. `loadbalancer.conf` mein `least_conn` hata do (plain round-robin). Farq samajh aata hai?
3. Ek app container `stop` karo beech load mein. Koi request fail hui? Nginx ne kya kiya?
4. `--scale app=1` vs `--scale app=5` — Part C ka load test dono par chala kar p95 compare karo.
5. Apne alfaaz: stateless service load balancing ke liye kyun zaroori hai? ip_hash kab chahiye?

Jab 3 instances par traffic distribute hota dikh jaye, `03-load-testing` par jao.
