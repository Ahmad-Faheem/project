# TraceLink — Phase 5 Notes (Flow: Rate Limit → Observe → Codify Infra)

Same style: heading → crisp points → chhoti wajah.
Phase 5 ka maqsad: production-grade banana — protect (rate limit), dekho (monitoring),
code se infra (Terraform).

---

## 1. Rate Limiting — Concepts

- Rate limit = ek client ko window mein itni hi requests, zyada par 429
- Kyun — brute-force, spam, scraping, ek banda sab ko choke na kare
- 429 Too Many Requests + `Retry-After` header
- Fixed window = boundary par burst (kharabi); Sliding window = hamesha pichle 60s (burst nahi) ← hum
- Distributed = sab app instances ek Redis count share karein
- Fail open (allow) vs fail closed (block) — URL shortener = fail open (availability)

---

## 2. Rate Limiting — Code

- `ratelimit.py`: per client Redis sorted set (timestamps)
- ZREMRANGEBYSCORE (purane hatao) → ZCARD (count) → limit par 429 → warna ZADD+EXPIRE
- sab ek pipeline mein (ek round-trip)
- client ID = asli IP (X-Forwarded-For); limit 30/60s `/shorten` par
- Nginx limit (Phase 1) motay hisaab; yeh exact + shared

---

## 3. Observability — Concepts

- Observability = logs + metrics + traces se andar ki haalat
- Metric = waqt ke saath number (redirects/s, hit ratio)
- Prometheus = metrics DB; `/metrics` ko scrape (PULL) kare har 10s
- Pull model = Prometheus khud maange (app push nahi)
- Grafana = charts/dashboards Prometheus data se
- Counter (barhta) + rate() = per-second; PromQL = query language

---

## 4. Observability — Setup

- `metrics.py`: 5 counters (redirects, cache hit/miss, links created, rate-limited), `.inc()`
- `/metrics` endpoint (make_asgi_app) — Prometheus yahan se parhe
- `monitoring/prometheus.yml` = kya + kitni der mein scrape
- Grafana auto-provisioned: datasource + ready dashboard JSON
- UIs: Prometheus 9090, Grafana 3000 (admin/admin)
- Security: 9090/3000/metrics production mein public nahi; grafana password badlo

---

## 5. Terraform (IaC) — Concepts

- IaC = infra ko code se declare (server, firewall, network)
- Declarative = "kya chahiye" likho; Terraform "kaise" khud kare
- Provider (cloud plugin) / Resource (banne wali cheez) / Variable (reuse + secrets)
- State file = Terraform ka record (secrets ho sakte — git mein kabhi nahi)
- plan (dekho) / apply (banao) / destroy (mitao)
- cloud-init = pehle boot par script (Docker install) — manual apt ki jagah

---

## 6. Terraform — Files (`infra/`)

- `main.tf` — provider + ssh key + droplet (cloud-init Docker) + firewall (22/80/443)
- `variables.tf` / `outputs.tf` / `terraform.tfvars.example`
- `.gitignore` — state + tfvars commit se roke
- Example DigitalOcean par; Hostinger ka TF provider nahi (concept ke liye parho)

---

## 7. Terraform — Workflow

- `terraform init` (provider download) → `plan` (preview) → `apply` (banao) → `output` (IP)
- phir prod compose + .env upload → `docker compose up -d` (ya CI/CD)
- `terraform destroy` = sab delete
- State idempotent — dobara apply sirf farq lagaye; team mein remote state

---

## 8. Pura Picture (project ka ikhtitaam)

```
terraform apply ──> server + firewall + docker (code se)
       │
docker-compose.prod ──> app + db + redis + mongo + worker + lb
       │
CI/CD (Phase 2) ──> git push = build + deploy
       │
rate limit ──> abuse se bachao
       │
Prometheus + Grafana ──> sab monitored
```

---

## 9. Golden Rules

- Sliding window — fixed ka boundary burst mat lao
- Limit distributed (Redis) — per-instance nahi
- Fail open URL shortener mein — availability
- Dekhe baghair mat chalao — metrics + dashboards
- Monitoring/metrics endpoints public nahi
- Infra code mein — state git se bahar, secrets variables mein
- destroy se paisa bachao (test infra)

---

## 10. 5-Phase Journey (ek nazar)

- Phase 1 — monolith + VPS + security (bunyaad)
- Phase 2 — Docker + CI/CD (automation)
- Phase 3 — cache + load balancing + load test (read scale)
- Phase 4 — queue + workers + Mongo (write scale)
- Phase 5 — rate limit + monitoring + Terraform (production-grade)
