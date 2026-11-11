# Phase 5 — Part B: Observability (Prometheus + Grafana)

"Dekhe baghair chalao" sab se bara khatra hai. Observability = system andar kya kar raha hai
yeh real-time dekhna. Prometheus numbers jama karta hai, Grafana unke charts banata hai.

---

## Step 1 — Concepts

- **Observability** = logs + metrics + traces se system ki andar ki haalat samajhna
- **Metric** = waqt ke saath ek number (redirects/sec, cache hit ratio, CPU)
- **Prometheus** = metrics ka database; app ke `/metrics` ko **scrape** (pull) karta har 10s
- **Scrape / pull model** = Prometheus khud ja kar maangta (app push nahi karta)
- **Grafana** = dashboards/charts banata Prometheus ke data se
- **Counter** = sirf barhta number (total events); **rate()** se per-second nikaalte hain
- **PromQL** = Prometheus ki query language (jaise `rate(tracelink_redirects_total[1m])`)
- **Alerting** = threshold cross ho to notify (yeh agla qadam, yahan setup tak)

---

## Step 2 — App metrics (`app/metrics.py`)

Humne 5 counters banaye, code mein `.inc()` lagaya:
- `tracelink_redirects_total` — kitne redirects
- `tracelink_cache_hits_total` / `_cache_misses_total` — cache ki performance
- `tracelink_links_created_total` — kitne links bane
- `tracelink_rate_limited_total` — kitni 429
- `/metrics` endpoint (`make_asgi_app`) — Prometheus yahan se parhta hai

---

## Step 3 — Prometheus + Grafana (compose)

`docker-compose.yml` mein ab `prometheus` aur `grafana` services hain:
- `monitoring/prometheus.yml` — kya scrape karna (`nginx:80/metrics`), kitni der mein (10s)
- Grafana auto-provisioned: datasource (Prometheus) + ek ready dashboard JSON

```bash
docker compose up --build
```
- Prometheus UI: `http://localhost:9090` → Status → Targets (tracelink "UP" hona chahiye)
- Grafana: `http://localhost:3000` (login `admin`/`admin`) → Dashboards → "TraceLink"

---

## Step 4 — Dashboards ko zinda dekho

- Kuch links banao + hit karo (ya k6 Phase 3 wala load test chalao)
- Grafana "TraceLink" dashboard khol kar dekho:
  - Redirects/sec barhta
  - Cache hit ratio (cache garam hote hi upar)
  - Links created/sec
  - Rate-limited/sec (limit cross karne par spike)
- Prometheus par khud PromQL try karo: `rate(tracelink_redirects_total[1m])`

---

## Step 5 — Security (yaad rahe)

- `/metrics`, Prometheus (9090), Grafana (3000) internal hain — production mein inhe internet
  par expose **mat** karo (firewall band rakho, ya sirf VPN/SSH tunnel se khola)
- Grafana ka default `admin/admin` production mein zaroor badlo (`GRAFANA_PASSWORD`)

---

## Verification checklist

- [ ] Prometheus Targets mein tracelink "UP"
- [ ] `curl localhost:8000/metrics` counters deta hai
- [ ] Grafana "TraceLink" dashboard numbers dikhata hai
- [ ] load test chalane par charts hilte hain
- [ ] 9090/3000 production mein public nahi

---

## Exercises

1. k6 redirect test chalao, Grafana par "Redirects/sec" live barhta dekho.
2. Cache off vs on — "Cache hit ratio" panel ka farq.
3. Rate limit cross karo, "Rate-limited/sec" spike dekho.
4. PromQL: `rate(tracelink_cache_hits_total[5m])` chala kar samajho `rate()` kya karta hai.
5. Apne alfaaz: pull model (Prometheus scrape) push model se behtar kyun ho sakta?

Jab dashboards hilte dikh jayen, `03-terraform` par jao.
