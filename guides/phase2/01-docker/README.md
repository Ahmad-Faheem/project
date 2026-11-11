# Phase 2 — Part A: Docker (Containerization)

Phase 1 mein app server par haath se install hui. Masla: "mere laptop par chalti hai,
server par nahi" — Python version, OS libraries, missing package. Docker is dard ko khatam
karta hai: app + uske saare dependencies ek **container** mein band, jo har jagah same chalta hai.

---

## Step 1 — Concepts (pehle yeh samjho)

- **Image** = ek blueprint/recipe (app + Python + libraries), read-only. Ek dafa banti hai.
- **Container** = us image ka chalta hua instance. Ek image se kai container ban sakte hain.
- **Image vs VM** — VM poora OS chalata hai (bhaari, GBs). Container host ka kernel share karta
  hai, sirf app + libs (halka, MBs, seconds mein start).
- **Dockerfile** = image banane ki recipe, line-by-line.
- **Layer + cache** — Dockerfile ki har line ek layer. Docker unchanged layers reuse karta hai.
  Isi liye `requirements` pehle copy karte hain: code badle to bhi `pip install` dobara nahi chalta.
- **Registry** = images rakhne ki jagah (Docker Hub, GHCR). CI yahan image push karti hai, server pull.

---

## Step 2 — Docker install karo

- Laptop (Windows): Docker Desktop install karo.
- Check: `docker --version` aur `docker compose version`.
- Pehla test: `docker run hello-world` — "Hello from Docker!" aana chahiye.

---

## Step 3 — Dockerfile samjho (`Dockerfile`)

Hamari file **multi-stage** hai — do hisse:

- **builder stage** — yahan `pip install` hota hai, venv banta hai. Build tools yahin reh jate hain.
- **final stage** — sirf ready venv + app code copy; chhoti aur saaf image.
- `FROM python:3.12-slim` — exact version pin (`:latest` kabhi nahi, warna build badal jate hain).
- `COPY requirements.txt` **pehle**, phir `pip install`, phir code — layer cache ka faida.
- `useradd appuser` + `USER appuser` — container ke andar **root nahi** (security).
- `HEALTHCHECK` — Docker khud `/health` check kar ke "healthy/unhealthy" batata hai.
- `CMD uvicorn ... --workers 2` — koi `--reload` nahi (woh sirf development).

`.dockerignore` kyun? — build ke waqt `.git`, `.env`, `tests`, `venv` image mein na jayen
(chhoti image + secret leak na ho). `.gitignore` jaisa hi, lekin Docker ke liye.

---

## Step 4 — Image bana kar chalao (akela)

```bash
docker build -t tracelink:dev .
docker images                       # apni image dekho
```
Akela container Postgres ke baghair crash karega (DB chahiye). Isi liye compose (Step 5).
Build ke dauran dekho: pehli dafa slow, dusri dafa (code change) fast — layer cache.

---

## Step 5 — docker compose (app + database ek saath)

**Concept:** Asli app ko kai cheezein chahiye (app + DB). `docker-compose.yml` sab ko ek saath
define aur chalata hai. Services ek private network par hote hain, jahan har service apne **naam**
se milti hai — is liye app DB ko `db` host par dhoondti hai, `localhost` par nahi.

```bash
docker compose up --build
```
`docker-compose.yml` ki ahem baatein:
- `db` service = `postgres:16-alpine`, data ek **named volume** `pgdata` mein (container hatao to bhi data bache).
- `healthcheck` + `depends_on: condition: service_healthy` — app tab start ho jab DB tayyar ho.
- `DATABASE_URL` mein host `db` (service ka naam), `localhost` nahi.
- `ports: "8000:8000"` — host:container; browser `localhost:8000` par.

Test: `http://localhost:8000/docs` aur `curl` se shorten/redirect. Band karna: `Ctrl+C`,
phir `docker compose down` (data rakhna ho to volume na hatao; `down -v` volume bhi hatata hai).

Logs: `docker compose logs -f app`. Container ke andar jaana: `docker compose exec app sh`.

---

## Step 6 — Database migrations (Alembic) — create_all ki jagah

**Masla:** `Base.metadata.create_all` sirf nayi table banata hai, maujooda table **badalna**
(nayi column add) nahi jaanta. Team/production mein schema versioned hona chahiye.

**Hal — Alembic:** har schema change ek "migration" file (upgrade/downgrade), version ke saath.

```bash
pip install -r requirements-dev.txt
alembic upgrade head        # saari pending migrations apply (initial links table banti hai)
```
- `migrations/versions/0001_initial.py` = pehli migration (links table + index).
- Aage model badlo to: `alembic revision --autogenerate -m "add clicks column"` → review → `alembic upgrade head`.
- Production mein `AUTO_CREATE_TABLES=false` (compose.prod mein set hai) — ab Alembic schema ka malik.

CI/CD deploy step migrations khud chalata hai (`alembic upgrade head`) — Part B mein.

---

## Verification checklist

- [ ] `docker build` ek image banata hai; `docker images` mein dikhti hai
- [ ] `docker compose up` app + db dono chalata hai; `/docs` khulta hai
- [ ] shorten + redirect (307) compose ke andar kaam karta hai
- [ ] `docker compose down` ke baad dobara `up` par data mojood (volume)
- [ ] `alembic upgrade head` saaf chalta hai

---

## Exercises

1. Code mein ek chhoti tabdeeli karo, `docker build` dobara chalao. Kaunsi layers "CACHED"
   dikhti hain, kaunsi dobara chaleen? `requirements.txt` badal kar farq dekho.
2. `docker compose up` ke baad `docker compose exec app sh` chala kar `whoami` karo — kaun user?
   (root nahi hona chahiye — kyun zaroori hai?)
3. `docker compose down` (bina `-v`) phir `up` — purane links bache? Ab `down -v` phir `up` — bache?
4. `.dockerignore` se `tests` hata do, build karo, image size compare karo. Wapas daal do.
5. Apne alfaaz: image aur container mein kya farq hai? Ek VM se container halka kyun?

Jab compose chal jaye to `02-ci-cd` par jao.
