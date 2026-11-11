# Phase 4 — Part A: Message Queue (decoupling writes)

Ab tak redirect read-side scale ho gaya (cache + load balancing). Lekin agar hum har click
ka data (IP, time, browser, referrer) **redirect ke waqt** main DB mein likhein, to har click
ek write ban jata hai — millions of clicks = DB crash. Hal: **queue**.

---

## Step 1 — Concepts

- **Message queue** = beech ka buffer. Producer kaam "daal" deta hai, consumer baad mein "uthata" hai.
- **Producer** = jo kaam daale (hamara web app — redirect par click event push karta)
- **Consumer / worker** = jo kaam uthaye (alag process — batch mein analytics DB likhe)
- **Decoupling** = fast read path (redirect) ko slow write path (DB insert) se alag karna
- **Async (asynchronous)** = user ko fauran jawab do, bhaari kaam background mein
- **FIFO** = first in, first out (jo pehle aaya pehle process)
- **Back-pressure** = consumer slow ho to queue mein kaam jama ho jaye (lost na ho) — buffer ka faida

Yahan queue ke liye **Redis list** use ki (producer `RPUSH`, worker `BLPOP`). Chhoti scale par
kaafi; bari scale par RabbitMQ/Kafka — concept wahi.

---

## Step 2 — Golden rule: analytics kabhi redirect na toote

- Click event push best-effort — Redis down ho to bhi redirect 307 deta hai
- `app/events.py` har error chup-chaap ignore karta (ek stat kho gaya, user ka redirect nahi)
- Test `test_redirect_works_without_queue` yahi sabit karta hai

---

## Step 3 — Code (`app/events.py` + `main.py`)

- `record_click(code, ip, user_agent, referrer)` → ek chhota JSON event `RPUSH` se queue mein
- `main.py redirect()`: pehle cache/DB se URL, phir `record_click(...)`, phir 307
- `request.client.host` + headers se IP/user-agent/referrer milte hain (Phase 1 ke
  `X-Forwarded-For` ki wajah se asli client IP)
- event size capped (user_agent 300, referrer 500) — queue na phoole

---

## Step 4 — Queue ko aankhon se dekho

```bash
docker compose up --build        # ab mongo + worker bhi chalenge
# kuch links hit karo (browser/curl)
docker compose exec redis redis-cli
> LLEN clicks:queue       # queue ki lambai (worker tez uthata, is liye aksar chhoti)
> LRANGE clicks:queue 0 5 # andar jhaank
```

---

## Verification checklist

- [ ] redirect par Redis `clicks:queue` mein events aate hain (worker uthane se pehle)
- [ ] Redis band karne par bhi redirect 307 deta hai
- [ ] event mein short_code, ts, ip, user_agent, referrer hain

---

## Exercises

1. Worker band karo (`docker compose stop worker`), 10 links hit karo, `LLEN clicks:queue` dekho.
   Queue barh gayi? Phir worker start karo — queue khali hui? (Back-pressure + catch-up.)
2. `events.py` mein `record_click` ko error throw karwa do (test ke liye) — kya redirect toota?
   Isse samjho best-effort kyun zaroori hai. Wapas theek karo.
3. Apne alfaaz: producer/consumer/decoupling kya hain? Async se user ko kya faida?

Jab queue mein events aate dikh jayen, `02-workers` par jao.
