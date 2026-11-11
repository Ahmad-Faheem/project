# Phase 4 — Part C: Analytics DB (right DB for the right job)

Clicks ab MongoDB mein jama ho rahe hain. Sawaal: Postgres hote hue bhi MongoDB kyun?
Jawab: har database ka ek kaam hota hai jisme wo best hai.

---

## Step 1 — Concepts: SQL vs NoSQL (kab kya)

- **Postgres (SQL / relational)** — hamara **source of truth** (links). Transactions, joins,
  constraints, exact schema. Links kam hain lekin sahi hone chahiye.
- **MongoDB (NoSQL / document)** — **click firehose**. Append-only, schema-light, bohat zyada
  volume, bulk writes fast. Clicks ko transaction/join nahi chahiye, speed + scale chahiye.
- **Polyglot persistence** = ek app, kai database — har data ke liye best fit wala.
- **Append-only** = sirf add hota, update/delete kam — analytics ka natural pattern.
- **Aggregation pipeline** = MongoDB ka tareeqa data ko group/sort/count karne ka (SQL ke
  GROUP BY jaisa).

---

## Step 2 — Why not just Postgres for clicks?

- Har click ek row = write load main DB par — wahi crash jo queue se bacha
- Clicks ka schema simple aur badalta rehta (naya field add) — document DB flexible
- Analytics queries (count, top referrers) bulk read — Mongo ismein theek
- Source of truth (links) alag rehta — analytics load se mehfooz

---

## Step 3 — Read API (`/stats/{short_code}` in `main.py`)

- `count_documents({short_code})` → total clicks
- aggregation pipeline → top 5 referrers (`$match` → `$group` → `$sort` → `$limit`)
- `MONGO_URL` khali ho to `{"analytics": "disabled"}` — app phir bhi chale

```bash
# kuch links hit karne ke baad:
curl http://localhost:8000/stats/YOURCODE
```
Output: total_clicks + top_referrers.

---

## Step 4 — Index (analytics bhi tez)

Clicks barhen to `short_code` par index chahiye (warna har stats query poori collection scan kare):
```bash
docker compose exec mongo mongosh
> use tracelink
> db.clicks.createIndex({ short_code: 1 })
> db.clicks.createIndex({ ts: 1 })      # time-range queries ke liye
```
Yaad hai Phase 1 ka Postgres index? Wahi usool, doosre DB mein.

---

## Step 5 — Pura data flow (ek nazar)

```
Click → app redirect (fast) → RPUSH event → Redis queue
                                                │
                                   worker BLPOP (batch of 100)
                                                │
                                   insert_many → MongoDB (clicks)
                                                │
                              /stats/{code} ← aggregation read
```
Main DB (Postgres) is poore raste mein kabhi touch nahi hua — yahi Phase 4 ka maqsad.

---

## Verification checklist

- [ ] `/stats/{code}` total_clicks aur top_referrers deta hai
- [ ] `MONGO_URL` khali kar ke bhi app chalta hai (analytics disabled)
- [ ] `createIndex` ke baad stats query tez
- [ ] Postgres par click writes nahi jate (sirf links waha hain)

---

## Exercises

1. 3 alag referrer header ke saath ek code hit karo (`curl -H "Referer: https://x.com" ...`).
   `/stats/{code}` mein top_referrers sahi aaye?
2. `db.clicks` par index banao, phir `db.clicks.find({short_code:"X"}).explain()` mein
   "IXSCAN" vs "COLLSCAN" dekho. Farq?
3. Apne alfaaz: Postgres links ke liye, Mongo clicks ke liye — teen wajah likho.
4. Socho: agar clicks bhi Postgres mein daalte to kaun si problem aati jo queue+Mongo se bachi?

Yeh chal jaye to Phase 4 mukammal. Phase 5 (Terraform IaC + rate limiting + Prometheus/Grafana)
akhri phase — jahan infrastructure code se banegi aur sab kuch monitor hoga.
