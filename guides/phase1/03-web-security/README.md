# Phase 1 — Part C: Web Security Cheatsheet

Yeh file cheatsheet ki tarah likhi hai. Har attack ka ek block:
**Masla → TraceLink mein kya ho sakta tha → Humne kaise fix kiya → Khud verify karo.**
Baad mein sirf yeh file khol kar sab kuch yaad aa jayega.

---

## Lab setup (ek dafa)

Attacks khud chala kar dekhne ke liye vulnerable routes `.env` mein on karo:
```
DEMO_MODE=true
```
Phir `uvicorn app.main:app --reload`. Ab `/demo/*` routes zinda hain aur
`http://localhost:8000/docs` par "security-lab (vulnerable!)" section dikhega.

Attacker-side HTML files `security-lab/` folder mein hain — unhe browser mein
double-click se kholo (yeh "koi doosri website" simulate karti hain).

**Kaam khatam hone par `DEMO_MODE=false` kar do. Server par yeh kabhi true nahi.**

Ek ahem baat jo har jagah lagti hai — **Defence in Depth**: ek hi cheez ko kai layers
par roko. Agar ek layer fail ho jaye to doosri bacha le. TraceLink mein har attack
2–3 layers se ruka hai, sirf ek se nahi.

---

## Attack 1 — Unvalidated / Open Redirect  ⭐ (hamare project ka #1 khatra)

**Masla:** Link shortener ka kaam hi redirect karna hai. Agar koi bhi URL shorten ho
sakta hai, to attacker `tracelink.com/abc123` banaye jo bank ki nakli site par le jaye.
Log TraceLink par bharosa kar ke click karenge. Isse phishing, aur `javascript:`/`data:`
URLs se XSS bhi ho sakta hai. Server-side `http://169.254.169.254` (cloud metadata) ya
`http://127.0.0.1:5432` jaise andar ke pate = SSRF.

**TraceLink mein kahan:** `POST /shorten` ka `long_url`.

**Fix (`app/schemas.py` + `app/security.py`) — 2 layers:**
- Layer 1: Pydantic `HttpUrl` sirf `http`/`https` leta hai. `javascript:alert(1)` yahin 422 par mar jata hai.
- Layer 2: `validate_target_url()` — scheme dubara check, `localhost`/`127.0.0.1`/metadata IP blocklist,
  private/reserved IP ranges (`10.x`, `192.168.x`, `169.254.x`) block, aur TraceLink → TraceLink loop block.
- Extra: `GET /{code}+` **preview** route — user destination pehle dekh sakta hai bina gaye (bit.ly ka `+`).

**Verify:**
```bash
curl -X POST localhost:8000/shorten -H "Content-Type: application/json" -d '{"long_url":"javascript:alert(1)"}'   # 422
curl -X POST localhost:8000/shorten -H "Content-Type: application/json" -d '{"long_url":"http://169.254.169.254/"}' # 400
curl -X POST localhost:8000/shorten -H "Content-Type: application/json" -d '{"long_url":"http://192.168.1.1/"}'     # 400
curl -X POST localhost:8000/shorten -H "Content-Type: application/json" -d '{"long_url":"https://www.google.com"}'  # 201 OK
```

---

## Attack 2 — XSS (Cross-Site Scripting)

**Masla:** Attacker ki JavaScript peedit ke browser mein chal jati hai. Phir wo cookies
chura sakti hai, actions kar sakti hai. Do kism: **Reflected** (payload URL/input se seedha
page par echo) aur **Stored** (payload DB mein save, har visitor ko chale).

**TraceLink mein kahan:** Jahan hum user ka URL ya short code screen par dikhate hain.
Agar frontend `innerHTML = userData` karta, to `<img src=x onerror=alert(...)>` chal jata.

**Fix — 3 layers:**
1. **Output escaping:** `app/static/app.js` kabhi `innerHTML` use nahi karta — sirf
   `element.textContent` aur `link.href`. `<` text ban jata hai, tag nahi.
   (Backend HTML ke liye `html.escape()` — dekho `/demo/xss-safe`.)
2. **Input validation:** `HttpUrl` `javascript:` URLs pehle hi reject kar deta hai.
3. **CSP** (Attack 8): bhool-chook se payload aa bhi jaye to browser inline script chalne hi nahi deta.

**Verify (lab):**
- `http://localhost:8000/demo/xss?name=<script>alert(1)</script>` → alert chal jata hai (vulnerable).
- `http://localhost:8000/demo/xss-safe?name=<script>alert(1)</script>` → text dikhta hai, kuch nahi chalta.
- Main page par `long_url` mein `security-lab/xss-payloads.txt` wale payload daalo → 422 ya safe text.

---

## Attack 3 — CSRF (Cross-Site Request Forgery)

**Masla:** Tum TraceLink mein logged in ho (cookie browser mein hai). Attacker ki site
chup-chaap tumhare browser se TraceLink par request bhejti hai — browser cookie khud laga
deta hai — aur tumhari marzi ke baghair action ho jata hai (jaise "sab links delete").

**Zaroori concept:** CSRF **cookie-based auth** par chalta hai. TraceLink ki asli API
stateless hai (koi login cookie nahi), is liye wo CSRF se mehfooz hai — lekin jaise hi
tum cookie-login add karoge, khatra aa jata hai. Is liye lab mein ek chhota cookie-login banaya.

**Fix — 2 layers:**
1. **State-change kabhi GET par nahi, sirf POST.** (GET links crawlers/prefetch bhi chala dete hain.)
2. **SameSite cookies + CSRF token.** `SameSite=Lax` (aaj browser default) cross-site POST par
   cookie bhejta hi nahi. Upar se ek secret CSRF token jo attacker ko pata nahi.

**Verify (lab):**
1. `http://localhost:8000/demo/csrf/login` kholo (cookie set).
2. `security-lab/csrf-attacker.html` browser mein kholo. Isme do attacks hain (comments parho):
   - GET-based `/demo/csrf/delete-all` → **chal jata hai** (yahi dikhata hai ke GET par state change kyun ghalat hai).
   - POST-based `/demo/csrf/delete-all-safe` → **fail** (SameSite cookie drop + token galat → 403).

---

## Attack 4 — Insecure Local Storage (exposed JWT/tokens)

**Masla:** Login token (JWT) `localStorage` mein rakhna aam hai lekin khatarnak: `localStorage`
ko **koi bhi JavaScript** parh sakti hai. Ek choti si XSS = pura token chori = attacker tumhara
account le gaya. `localStorage` mein secrets kabhi nahi.

**TraceLink mein kahan:** `app/static/app.js` jaan-boojh kar client-side **kuch bhi store
nahi karta** — na token, na user data. Phase 1 ki API ko auth ki zaroorat hi nahi.

**Fix (jab auth aaye):** Token ko **`HttpOnly` cookie** mein rakho — JavaScript use parh hi
nahi sakti (sirf browser DB tak bhejta hai), is liye XSS token chura nahi sakti. Saath
`Secure` (sirf HTTPS) + `SameSite=Lax/Strict`. localStorage sirf non-secret cheezon ke liye
(theme, draft text).

**Verify:** DevTools → Application → Local Storage → `localhost:8000`. Khali hona chahiye.
`/demo/csrf/login` ka cookie Application → Cookies mein "HttpOnly ✓" ke saath dikhega —
console mein `document.cookie` likho, wo cookie nazar nahi aayegi (yahi HttpOnly ka faida).

---

## Attack 5 — Clickjacking

**Masla:** Attacker TraceLink ko ek **hidden/transparent iframe** mein load karta hai aur
uske upar nakli buttons rakhta hai. User samajhta hai wo "Prize claim" button daba raha hai,
asal mein neeche TraceLink ka koi button dabta hai. "UI redress attack".

**Fix — 2 headers (`app/security.py`):**
- `X-Frame-Options: DENY` (purane browsers)
- CSP `frame-ancestors 'none'` (naye browsers) — dono "mujhe kisi iframe mein mat daalo" kehte hain.
- Nginx bhi `X-Frame-Options: DENY` lagata hai (defence in depth).

**Verify:** `security-lab/clickjacking-attacker.html` kholo. Iframe **khali** rahega aur console
mein "refused to display ... in a frame" error aayega. Test karne ke liye header hata kar
(middleware comment kar ke) dubara kholo — ab TraceLink iframe mein dikhegi. Wapas enable karo.

---

## Attack 6 — Exposed API Keys & Secrets

**Masla:** Password/API key code mein hardcode karna = jo repo dekhe uske paas key. Frontend
JS mein key dalna to aur bura — browser mein sab ko nazar aati hai. Aur agar ek dafa git mein
commit ho jaye, to history se delete karne par bhi purane commits mein zinda rehti hai.

**Fix:**
- Secrets sirf `.env` se (`app/config.py`), jo `.gitignore` mein hai. Code mein kabhi nahi.
- `.env.example` commit hota hai (sirf variable naam, dummy values).
- Server par `.env` ki permission `chmod 600`.
- Frontend (`app.js`) mein koi secret nahi — API ko client-side key chahiye hi nahi.
- Agar secret git mein leak ho jaye: **use turant rotate karo** (naya password banao), phir
  history clean karo (`git filter-repo` / BFG). Sirf delete kaafi nahi — maano wo leak ho chuki.

**Verify (lab):** `/demo/leak` DB password ugal deta hai — yeh dikhata hai ke debug/verbose
routes kaise secrets leak karte hain. Asli app mein aisa koi route nahi.
```bash
grep -rn "password" app/        # sirf comments/variable naam milne chahiye, koi asli value nahi
git check-ignore .env           # ".env" print hona chahiye (yani ignored hai)
```

---

## Attack 7 — Insecure / Outdated Dependencies

**Masla:** Tumhara code sahi ho, lekin ek purana package (FastAPI, ya koi npm package) mein
known vulnerability (CVE) ho — attacker usi se ghus jata hai. "Supply chain" attack.

**Fix:**
- Versions **pin** karo (`requirements.txt` mein `==`), taake build dobara same ho.
- Regularly scan karo. Python:
  ```bash
  pip install -r requirements-dev.txt
  pip-audit            # installed packages ko known CVEs se match karta hai
  bandit -r app        # tumhare apne code mein security bugs dhoondhta hai
  ```
- Frontend (jab npm aaye): `npm audit`, `npm audit fix`.
- Phase 2 mein yeh CI pipeline ka hissa banega — har push par auto scan, vulnerable hua to build fail.

**Verify:** `pip-audit` chalao. Koi "known vulnerability" aaye to us package ka version badhao.

---

## Attack 8 — CSP Misconfiguration (Content Security Policy)

**Masla:** CSP ek header hai jo browser ko batata hai "scripts/styles sirf in jagahon se
chalao". Sahi CSP XSS ki aakhri deewar hai. Lekin galat CSP bekaar hoti hai — sab se aam
galti `script-src 'unsafe-inline'` likhna, jo inline `<script>` dobara allow kar deta hai
yaani poori CSP ka faida khatam.

**TraceLink ki CSP (`app/security.py`):**
```
default-src 'self'; script-src 'self'; style-src 'self';
img-src 'self' data:; connect-src 'self';
frame-ancestors 'none'; form-action 'self'; base-uri 'self'; object-src 'none'
```
- `'self'` = sirf hamare apne origin se. **`'unsafe-inline'` jaan-boojh kar nahi** — isi liye
  frontend mein koi inline `<script>`/`<style>` nahi, sab alag `.js`/`.css` files mein.
- Yeh middleware har response par lagta hai, siwaye `/docs` aur `/demo` ke (woh CDN/inline use karte hain).

**Verify:**
```bash
curl -I localhost:8000/ | grep -i content-security-policy
```
Phir browser mein `/demo/xss-csp?name=<script>alert(1)</script>` kholo — payload HTML mein
aata hai lekin **chalta nahi**, console mein CSP violation. Yeh dikhata hai ke CSP XSS ko
rokta hai chahe escaping fail ho jaye.

---

## Bonus — SQL Injection

**Masla:** User input seedha SQL text mein chipkana. `code = x' OR '1'='1` poori table khol deta
hai; `DROP TABLE` tak possible. Database-wali har app ka sab se purana khatra.

**Fix:** **Parameterised queries.** SQL aur values alag bhejo — value kabhi SQL ka "matlab"
nahi badal sakti. TraceLink SQLAlchemy ORM use karta hai (`db.query(Link).filter(...)`), jo
hamesha parameterise karta hai. Raw SQL likhna ho to `text("... WHERE x = :val")` + dict.

**Verify (lab):**
- `/demo/sqli?code=x' OR '1'='1` → **saari rows** leak (vulnerable, f-string se bani query).
- `/demo/sqli-safe?code=x' OR '1'='1` → 0 rows (parameterised).
`security-lab/sqli-payloads.txt` mein aur payloads hain.

---

## Bonus — Rate Limiting (intro)

**Masla:** Koi `/shorten` ko second mein hazaron baar hit kare → DB bhar jaye / server down
(DoS), ya brute-force. 

**Fix (abhi basic):** Nginx `limit_req` (`deploy/nginx/tracelink.conf`) — per IP 5 req/s,
burst 10, phir `429 Too Many Requests`. Yeh app ke bahar, saste mein ruk jata hai.
Phase 5 mein Redis se proper sliding-window limiter banega (per-user, distributed).

**Verify (server par):** `for i in $(seq 1 30); do curl -s -o /dev/null -w "%{http_code} " -X POST https://DOMAIN/shorten -H "Content-Type: application/json" -d '{"long_url":"https://x.com"}'; done` — kuch 201 ke baad 429 aane lagenge.

---

## Master cheatsheet table

| # | Attack | Fix (ek line) | TraceLink file |
|---|--------|---------------|----------------|
| 1 | Unvalidated Redirect / SSRF | scheme + private-IP + blocklist validation, preview route | `security.py`, `schemas.py` |
| 2 | XSS | output escaping (`textContent`) + input validation + CSP | `app.js`, `demo_security.py`, `security.py` |
| 3 | CSRF | POST-only state change + SameSite cookie + CSRF token | `demo_security.py` |
| 4 | Insecure Local Storage | tokens in HttpOnly cookies, nothing secret client-side | `app.js` |
| 5 | Clickjacking | `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'` | `security.py`, nginx |
| 6 | Exposed Secrets | `.env` + `.gitignore`, no keys in code/JS, rotate on leak | `config.py`, `.gitignore` |
| 7 | Insecure Dependencies | pin versions + `pip-audit`/`npm audit` in CI | `requirements*.txt` |
| 8 | CSP Misconfiguration | strict CSP, NO `unsafe-inline`, external JS/CSS files | `security.py`, static/ |
| 9 | SQL Injection | parameterised queries (ORM / `text(:param)`) | `main.py`, `demo_security.py` |
| 10 | DoS / abuse | Nginx rate limit now, Redis later | nginx, Phase 5 |

Golden rules: **(1)** user input par kabhi bharosa nahi, **(2)** defence in depth — har khatra
kai layers par roko, **(3)** secrets code se bahar, **(4)** least privilege — jo cheez chahiye
bas wohi khula rakho.

---

## Exercises

1. `/demo/sqli` par `x' UNION SELECT table_name, column_name FROM information_schema.columns --`
   chala kar database ka structure nikaalo. Phir `/demo/sqli-safe` par wahi — farq likho.
2. `app/security.py` mein CSP se `frame-ancestors 'none'` hata do, clickjacking-attacker.html
   dubara kholo. Ab iframe bhar gaya? Wapas daalo.
3. CSP mein `script-src 'self'` ko `script-src 'self' 'unsafe-inline'` kar do. `/demo/xss-csp`
   wala payload ab chal gaya? Yeh #8 ki poori kahani hai. Wapas theek karo.
4. `.env` mein ek fake `SECRET_KEY=abc123` daalo, commit karne ki koshish karo
   (`git add .env`) — git kya kehta hai aur kyun?
5. `pip-audit` chalao. Agar koi vulnerability aaye, us package ko kaise upgrade karoge taake
   baaqi app na toote?
6. Apne alfaaz mein "defence in depth" ki misaal do — TraceLink mein kaunsa ek attack 3
   alag layers se ruka hai?
