# Phase 4 — Part B: Workers (background consumers)

Worker ek alag process/container hai jo web app se judaa chalta hai. Uska kaam: queue se
click events uthao, batch banao, ek saath analytics DB mein likho.

---

## Step 1 — Concepts

- **Worker** = background process, koi HTTP request handle nahi karta, sirf queue consume karta
- **Separate process/container** = app aur worker alag — ek dusre ko slow na karein, alag scale hon
- **Batching** = 100 events jama kar ke ek write — 100 alag writes se bohat sasta
- **Blocking pop** (`BLPOP`) = CPU jalaaye baghair intezaar; event aate hi uth jaye
- **Graceful shutdown** = band hone se pehle current batch flush kar do (data na khoye)
- **Idempotency / at-least-once** = queue system aksar ek message do baar de sakta — design is
  liye aisa ho ke dohraav se nuqsaan na ho (yahan analytics mein ek extra click = minor)

---

## Step 2 — Code (`worker/worker.py`)

- `BLPOP clicks:queue` → ek event, 1s tak block
- `batch` list mein jama; flush jab **100 ho jaye YA 2 second guzar jayen** (jo pehle ho)
- `clicks.insert_many(batch)` → poora batch MongoDB mein ek call
- `SIGTERM/SIGINT` par `_running=False` → loop khatam, aakhri batch flush, phir exit
- Alag slim image (`worker/Dockerfile`) — sirf redis + pymongo, FastAPI nahi

Kyun batch + timeout dono? — Sirf "100 par flush" hota to kam traffic mein events atke rehte;
timeout guarantee deta hai ke 2s se zyada koi event na ruke.

---

## Step 3 — Chalao aur dekho

```bash
docker compose up --build
docker compose logs -f worker      # "wrote N clicks" lines aati dikhengi
```
Links hit karo, worker logs mein batches likhte dikhenge. Mongo mein jhaank:
```bash
docker compose exec mongo mongosh
> use tracelink
> db.clicks.countDocuments()
> db.clicks.find().limit(3)
```

---

## Step 4 — Workers scale karo

- Zyada traffic? Zyada workers: `docker compose up --scale worker=3`.
- `BLPOP` ki wajah se har event sirf ek worker ko milta hai (koi do baar process nahi).
- App replicas aur worker replicas **alag** scale hote hain — yahi decoupling ka asli faida.

---

## Verification checklist

- [ ] worker logs mein "wrote N clicks" aata hai
- [ ] `db.clicks.countDocuments()` barhta hai jaise links hit karte ho
- [ ] worker `stop` → `start` par queue ke jama events process ho jate hain
- [ ] `--scale worker=2` par dono kaam baantte hain (koi event do baar nahi)

---

## Exercises

1. `worker.py` mein `BATCH_SIZE=5`, `BATCH_TIMEOUT=10` karo. Kam traffic mein flush kab hota —
   size se ya timeout se? Zyada traffic mein?
2. Worker chalte hue `docker compose stop worker` (Ctrl+C jaisa) — logs mein "final flush" dikha?
   Graceful shutdown samjho.
3. `--scale worker=3` par bohat saare links hit karo. Teeno logs mein kaam bata? Koi click
   Mongo mein duplicate hua? (BLPOP guarantee.)
4. Apne alfaaz: batching 100 alag writes se sasta kyun? worker ko alag container kyun rakha?

Jab Mongo mein clicks jama hote dikh jayen, `03-analytics` par jao.
