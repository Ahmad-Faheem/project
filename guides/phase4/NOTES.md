# TraceLink — Phase 4 Notes (Flow: Queue → Worker → Analytics DB)

Same style: heading → crisp points → chhoti wajah.
Phase 4 ka maqsad: writes scale karna — har click ka data bina main DB ko maare save karna.

---

## 1. Kyun (problem)

- Har click ka data redirect par main DB mein likhna = har click ek write
- Millions clicks = DB crash (wahi dard jo read-side cache se bacha, ab write-side)
- Hal: redirect fauran do, data background mein save karo

---

## 2. Message Queue — Concepts

- Queue = beech ka buffer; producer daale, consumer baad mein uthaye
- Producer = web app (redirect par click event push)
- Consumer/worker = alag process (batch mein DB likhe)
- Decoupling = fast read path ko slow write path se alag
- Async = user ko fauran jawab, bhaari kaam background
- FIFO, back-pressure (consumer slow ho to queue jama ho, lost na ho)
- Yahan Redis list (RPUSH/BLPOP); bari scale par RabbitMQ/Kafka

---

## 3. Queue — Golden rule

- Analytics kabhi redirect na toote
- Click push best-effort — Redis down ho to bhi 307
- `events.py` har error chup ignore (ek stat gaya, redirect nahi)

---

## 4. Queue — Code

- `events.py record_click()` → chhota JSON event `RPUSH clicks:queue`
- `main.py redirect()` → URL nikalo → record_click → 307
- IP/user-agent/referrer headers se (X-Forwarded-For se asli IP)
- event size capped (queue na phoole)

---

## 5. Worker — Concepts

- Worker = background process, koi HTTP nahi, sirf queue consume
- Alag process/container = app ko slow na kare, alag scale ho
- Batching = 100 events ek write (100 alag se sasta)
- BLPOP = blocking pop, CPU jalaaye baghair intezaar
- Graceful shutdown = band hone se pehle batch flush
- at-least-once = message do baar aa sakta, design dohraav-safe ho

---

## 6. Worker — Code

- `worker/worker.py`: BLPOP → batch → flush at 100 OR 2s (jo pehle)
- `insert_many(batch)` = ek bulk write
- SIGTERM/SIGINT → loop khatam, final flush, exit
- alag slim image (sirf redis+pymongo)
- `--scale worker=3` = kaam baantein, koi event do baar nahi

---

## 7. Analytics DB — SQL vs NoSQL

- Postgres (SQL) = source of truth (links); transactions, joins, exact schema
- MongoDB (NoSQL) = click firehose; append-only, schema-light, bulk writes fast
- Polyglot persistence = ek app, kai DB, har data ko best fit
- Aggregation pipeline = Mongo ka group/sort/count (SQL GROUP BY jaisa)
- Clicks Postgres mein kyun nahi — write load wahi crash wapas layega

---

## 8. Analytics — Read + Index

- `/stats/{code}` = count_documents + top referrers (aggregation)
- `MONGO_URL` khali = analytics disabled, app phir bhi chale
- `createIndex({short_code:1})` / `({ts:1})` — warna har query COLLSCAN
- Wahi index usool jo Phase 1 Postgres mein tha

---

## 9. Pura Flow (ek nazar)

```
Click → app redirect (fast, cache/DB se URL) → RPUSH event → Redis queue
                                                      │
                                     worker BLPOP (batch 100 / 2s)
                                                      │
                                     insert_many → MongoDB (clicks)
                                                      │
                                /stats/{code} ← aggregation read
   (Postgres is poore raste mein kabhi touch nahi hua)
```

---

## 10. Golden Rules

- Analytics redirect na toote — best-effort push
- Fast path slow path se alag — queue beech mein
- Worker alag process — alag scale
- Batch writes — per-event write mehenga
- Right DB for right job — links=Postgres, clicks=Mongo
- Mongo par bhi index — warna slow

---

## 11. Aage kya

- Phase 5 — Terraform (IaC) + proper rate limiting (Redis sliding window) + Prometheus/Grafana (observability)
