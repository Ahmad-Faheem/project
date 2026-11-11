# TraceLink — Phase 1 Notes (Flow: Concept → Build → Deploy → Secure)

Precise revision notes. Har heading ke neeche crisp points, point ke aage chhoti wajah.
Base-62 ko yahan "encoding" kaha hai (encryption nahi — isme koi secret key nahi hoti).

---

## 1. Core Concepts (jo samajhna zaroori tha)

- Client → request, Server → response — har cheez isi par chalti hai
- Request ke 3 hisse: method (GET/POST), path (`/shorten`), body (JSON)
- Status codes: 201 Created, 307 Redirect, 404 Not Found, 422 Bad input, 500 Server bug
- 307 vs 301 — 307 use kiya, kyunke 301 browser cache kar leta hai aur analytics mar jate hain
- Base-62 encoding — DB id (1,2,3..) ko short code mein badalna; 62 URL-safe symbols
- Read-heavy system — link 1 baar banta, lakhon baar click; isi liye index aur (aage) cache
- Index on `short_code` — bina iske har redirect poori table scan karta

---

## 2. App Build (FastAPI + PostgreSQL)

- `config.py` — settings sirf `.env` se, koi default nahi (galat DB se chup-chaap connect na ho)
- `database.py` — engine = connection pool (reuse, har request naya connection mehenga)
- `get_db()` — session kholo, route ko do, `finally` mein band (error aaye ya na aaye)
- `models.py` — 1 class = 1 table; `created_at` ka waqt DATABASE lagata hai, Python nahi
- `shortener.py` — base-62 encode/decode, self-test ke saath
- `schemas.py` — `HttpUrl` sirf http/https leta hai; API ka contract
- `main.py` — `/shorten` mein `flush()` se id milti hai, phir code set kar ke `commit()` (ek transaction)

---

## 3. Local par Chalana (pehla verify)

- `python -m venv .venv` → alag environment, system Python ganda na ho
- `pip install -r requirements.txt` → pinned versions (`==`) taake build dobara same ho
- `.env` banao (`.env.example` se copy), apna DB password daalo
- `uvicorn app.main:app --reload` → code save par auto-restart (sirf development)
- Test: `curl` se POST /shorten → 201, GET /{code} → 307 + location header
- `/docs` → FastAPI khud interactive API page banata hai

---

## 4. Server Deployment (VPS par live)

- Architecture: Internet → Nginx (80/443) → uvicorn (127.0.0.1:8000) → Postgres (localhost)
- 3 alag layers kyun — Nginx bahar sambhale, app sirf localhost, DB sirf localhost
- SSH key login — password brute-force ho sakta, key nahi
- Non-root `deploy` user + sudo — root se roz ka kaam kabhi nahi (1 galti = pura server)
- Root login + password login band — sirf key se andar
- Firewall (ufw) — sirf 22, 80, 443 khule; 8000 aur 5432 kabhi nahi
- Postgres sirf `127.0.0.1` par sune — DB internet se reachable na ho
- systemd service — boot par start, crash par auto-restart, logs (`journalctl`)
- `--host 127.0.0.1 --workers 2` — sirf localhost bind, 2 process
- Nginx reverse proxy — SSL/rate-limit/load-balancing ka darwaza; `X-Forwarded-For` se asli client IP
- Domain na ho to `sslip.io` — IP ko free hostname bana deta hai, Let's Encrypt bhi de deta
- HTTPS (certbot) — free cert, auto-renew, HTTP→HTTPS redirect
- Redeploy = manual (`git pull` → `pip install` → `restart`) — yahi dard Phase 2 CI/CD ki wajah

---

## 5. Things to consider while preparing the App for Production

- use of `.env` for secrets — password/key code mein kabhi hardcode nahi
- `.gitignore` mein `.env` — secret kabhi git/history mein na jaye
- `.env.example` commit — naye bande ko pata chale kaun se vars chahiye
- `chmod 600 .env` — sirf owner parh sake
- take care of database connections — pool + `pool_pre_ping` (mara hua connection reuse na ho)
- session hamesha band (`finally`) — connection leak na ho
- take care of Encoding (Base-62) — yeh encryption nahi; id→code predictable hota hai
- predictable code ka hal — random code (`secrets`), taake `/1,/2,/3` se sab links guess na ho
- pinned dependency versions — build reproducible, surprise update na toote
- `DEBUG`/verbose off — error pages secrets/stack leak kar dete hain

---

## 6. Security — Attacks aur Fixes (cheatsheet)

- Unvalidated Redirect (#1 khatra) — scheme + private-IP + blocklist validate; preview route (`/code+`)
- XSS — output escaping (`textContent`, `html.escape`) + input validate + CSP
- CSRF — state sirf POST par + SameSite cookie + CSRF token
- Insecure Local Storage — token `HttpOnly` cookie mein, localStorage mein koi secret nahi
- Clickjacking — `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'`
- Exposed Secrets — `.env` + `.gitignore`; leak ho to turant rotate, phir history clean
- Insecure Dependencies — `pip-audit`/`npm audit`, versions pin; Phase 2 mein CI par auto
- CSP Misconfiguration — strict CSP, `'unsafe-inline'` kabhi nahi, JS/CSS alag files
- SQL Injection — parameterised query (ORM / `text(:param)`), input SQL text mein kabhi nahi
- Rate limiting — Nginx `limit_req` abhi; Phase 5 mein Redis sliding-window

---

## 7. Security Things to consider while Deploying an Application

- Cross Origin Policy → Restrict — CSP `connect-src 'self'`, CORS sirf apne origin ko (`*` kabhi nahi)
- Security headers har response par — CSP, X-Frame-Options, `X-Content-Type-Options: nosniff`, Referrer-Policy
- HTTPS enforce — HTTP→HTTPS redirect + HSTS (`Strict-Transport-Security`) HTTPS chalne ke baad
- Least privilege — sirf zaroori ports/users/permissions khule, baaqi band
- Defence in depth — har khatra 2-3 layers par roko (app + Nginx), ek fail ho to doosri bachaye
- `server_tokens off` — Nginx version attacker ko na dikhe
- Body/URL size limits — `client_max_body_size`, bade-upload abuse se bachao
- Rate limit at edge — DoS/brute-force Nginx hi par ruk jaye, app tak na aaye
- DEMO_MODE/debug routes server par kabhi on nahi — jaan-boojh ke vulnerable hain

---

## 8. Golden Rules (yaad rakhne wale)

- User input par kabhi bharosa nahi — sab validate/escape
- Defence in depth — ek layer kaafi nahi
- Secrets code se bahar — hamesha `.env`
- Least privilege — jo chahiye bas wohi khula
- Pehle logs parho, phir guess karo (debugging)

---

## 9. Flow (ek nazar mein)

```
Concept samjho
   └─> App likho (FastAPI + Postgres, .env se config)
          └─> Local par chalao aur verify (curl, /docs)
                 └─> VPS par deploy (SSH key → user → firewall → Postgres →
                      systemd → Nginx → domain/HTTPS)
                        └─> Secure karo (validation + headers + CSP + CORS restrict +
                             rate limit + dependency scan)
                               └─> Redeploy manual  ──(dard)──> Phase 2: Docker + CI/CD
```

---

## 10. Aage kya (baaqi 4 phases, 1-1 line)

- Phase 2 — Docker + GitHub Actions CI/CD (manual deploy aur scan automate)
- Phase 3 — Redis cache + Nginx load balancing + load testing (k6)
- Phase 4 — Message queue + workers + analytics DB (writes scale)
- Phase 5 — Terraform (IaC) + proper rate limiting + Prometheus/Grafana (observability)
