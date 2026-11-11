# Phase 1 — Part A: Concepts aur App Code

Is part mein tum TraceLink ki app ko samjhoge aur apne laptop par chalaoge.
Server par deploy karna Part B mein hai.

---

## Step 1 — Client-server aur HTTP samjho

Browser (client) server ko **request** bhejta hai, server **response** deta hai.

Request ke teen ahem hisse:
- **Method** — `GET` (data mango), `POST` (data bhejo)
- **Path** — `/shorten`, `/abc123`
- **Body** — POST ke saath JSON data

Response ka **status code** batata hai kya hua:

| Code | Matlab | Hum kahan use karte hain |
|------|--------|--------------------------|
| 200 | OK | `/health` |
| 201 | Created | `POST /shorten` (nayi cheez bani) |
| 307 | Temporary Redirect | `GET /{code}` |
| 301 | Permanent Redirect | **use nahi karte** (neeche wajah) |
| 404 | Not Found | ghalat short code |
| 422 | Validation failed | ghalat input (FastAPI khud deta hai) |
| 500 | Server error | hamara bug |

### 301 vs 307 — ek asli design decision
301 ka matlab "yeh link hamesha ke liye wahan chala gaya". Browser ise **cache** kar leta hai
aur agli baar hamare server ko poochhe baghair seedha long URL par chala jata hai.
Nateeja: Phase 4 mein click analytics kabhi nahi milenge. Is liye hum **307** use karte hain —
har click server tak aata hai.

---

## Step 2 — Base-62 encoding

Hum database ki integer `id` (1, 2, 3, ...) ko short code mein badalte hain.

- Decimal = 10 symbols, binary = 2 symbols, **base-62 = 62 symbols**: `0-9`, `a-z`, `A-Z`
- Sab characters URL-safe hain (koi `%20` jaisi encoding nahi chahiye)
- 6 characters = 62^6 = 56,800,235,584 unique codes

Algorithm wahi hai jo decimal → binary mein hota hai: number ko 62 se divide karo,
remainder note karo, repeat.

```
125 ÷ 62 = 2, remainder 1   -> symbol "1"
  2 ÷ 62 = 0, remainder 2   -> symbol "2"
reverse -> "21"
```

Self-test chalao:
```bash
python -m app.shortener
```

---

## Step 3 — Read-heavy system kya hota hai

Ek link **ek baar** banta hai (write), lakhon baar **click** hota hai (read).
Isi liye `short_code` column par **index** lagaya hai — bina index ke Postgres har redirect par
poori table scan karta. Phase 3 mein isi wajah se Redis cache lagayenge.

---

## Step 4 — Environment variables aur secrets

DB password code mein likhna = jo bhi repo dekhe, uska password.
Is liye:
- Config `.env` file se aati hai
- `.env` git mein **kabhi commit nahi hoti** (`.gitignore` dekho)
- `.env.example` commit hoti hai taake naya banda jaan sake kaun se variables chahiye

---

## Step 5 — File-by-file

| File | Kaam |
|------|------|
| `app/config.py` | `.env` se settings parhta hai. `database_url` = env var `DATABASE_URL`. Default nahi diya — `.env` missing ho to app start hi na ho, chup-chaap ghalat DB se connect hone se behtar. |
| `app/database.py` | `engine` = connection **pool** (har request par naya DB connection mehenga hai). `SessionLocal` = ek request ka unit of work. `get_db()` = FastAPI dependency: session kholo, route ko do, `finally` mein band karo. |
| `app/models.py` | Ek class = ek table. `server_default=func.now()`: waqt **database** lagata hai, Python nahi — kal 3 servers hon to bhi ek truth. |
| `app/shortener.py` | Base-62 encode/decode. |
| `app/schemas.py` | API ka contract. `HttpUrl` sirf `http://` / `https://` accept karta hai; `javascript:alert(1)` yahin 422 par reject. Unvalidated Redirect ke khilaf **pehli deewar**. |
| `app/main.py` | Routes. `/shorten` mein `db.flush()` INSERT bhejta hai taake `link.id` mile, phir short_code set kar ke `commit()` — dono ek transaction mein. |

### Jaan-boojh kar chhora hua security hole
`id -> base62` **predictable** hai. Koi `/1`, `/2`, `/3` try kar ke sab links enumerate kar sakta hai.
Part C mein fix karenge. Abhi yaad rakho.

---

## Step 6 — Local par chalana

### 6.1 PostgreSQL install karo
Windows: postgresql.org se installer. WSL/Linux: `sudo apt install postgresql`.

`psql` mein (Windows: "SQL Shell (psql)" app; Linux: `sudo -u postgres psql`):
```sql
CREATE USER tracelink WITH PASSWORD 'change_me';
CREATE DATABASE tracelink OWNER tracelink;
\q
```

### 6.2 App setup
```bash
cd tracelink
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / Mac
pip install -r requirements.txt
copy .env.example .env          # Windows   (Linux: cp .env.example .env)
```
Ab `.env` kholo aur `change_me` ki jagah apna password likho.

### 6.3 Run
```bash
uvicorn app.main:app --reload
```
`--reload` = code save karte hi server khud restart (sirf development mein).

Browser mein `http://localhost:8000/docs` kholo — FastAPI khud interactive API page banata hai.

### 6.4 Test
```bash
curl -X POST http://localhost:8000/shorten -H "Content-Type: application/json" -d "{\"long_url\": \"https://www.google.com\"}"
curl -i http://localhost:8000/1
```
Dusre command mein `HTTP/1.1 307` aur `location: https://www.google.com/` dikhna chahiye.
`-i` headers dikhata hai. Browser mein `/1` khologe to seedha Google khul jayega.

---

## Exercises (zaroori)

1. `"long_url": "javascript:alert(1)"` bhejo. Kaunsa status code aaya aur kyun?
2. `main.py` mein 307 ko 301 karo, browser mein `/1` do baar kholo, server logs dekho —
   dusri baar request aayi? (Wapas 307 kar dena.)
3. `db.flush()` hata kar chalao. Kya error aata hai? Kyun?
4. Apne alfaaz mein likho: index kyun lagaya, kis column par, aur kya hota agar na lagate.

### Naye routes (security-hardened version)
- `GET /` — frontend page (`app/static/index.html`)
- `GET /{code}+` — preview (bina redirect ke destination dekho)
- `/demo/*` — vulnerable security lab (sirf `DEMO_MODE=true`) — Part C mein use hoga

Jab local par 307 mil jaye to `02-server-deployment` par jao. Security sab `03-web-security` mein.
