# TraceLink — Phase 2 Notes (Flow: Containerize → Test → Automate → Deploy)

Precise revision notes, same style as Phase 1: heading → crisp points → chhoti wajah.
Phase 2 ka maqsad: manual deploy ko automatic banana (Docker + CI/CD).

---

## 1. Kyun (Phase 1 ka dard)

- "Mere laptop par chalti hai, server par nahi" — version/library mismatch
- Deploy manual tha — SSH, pull, install, restart, har baar
- Dependency scan manual tha — koi bhoolta to vulnerable code live chala jata

---

## 2. Docker — Concepts

- Image = blueprint (app + libs), read-only — ek dafa banti
- Container = image ka chalta instance — ek image se kai
- Container vs VM — VM poora OS (bhaari); container kernel share kare (halka, fast)
- Dockerfile = image banane ki recipe
- Layer + cache = har line ek layer; unchanged layers reuse hoti
- Registry = images rakhne ki jagah (GHCR); CI push kare, server pull

---

## 3. Dockerfile (hamari file)

- Multi-stage — builder (pip install) + final (sirf venv + code) → chhoti, saaf image
- `python:3.12-slim` exact pin — `:latest` kabhi nahi (reproducible build)
- `requirements` pehle copy, phir code — layer cache, `pip install` dobara na chale
- `useradd appuser` + `USER appuser` — container mein root nahi (security)
- `HEALTHCHECK` — Docker khud `/health` check kare
- `CMD uvicorn --workers 2` — koi `--reload` (woh sirf dev)
- `.dockerignore` — `.git/.env/tests/venv` image mein na jayen (size + secret safety)

---

## 4. docker compose (local dev)

- Ek command mein app + Postgres dono — `docker compose up --build`
- Services private network par — app DB ko `db` naam se dhoondhe, `localhost` nahi
- Named volume `pgdata` — container hatao to bhi data bache
- `depends_on: service_healthy` — app tab chale jab DB ready
- `down` = band; `down -v` = volume (data) bhi delete

---

## 5. Database Migrations (Alembic)

- `create_all` sirf nayi table banata — maujooda badalna nahi jaanta
- Alembic = har schema change ek versioned migration (upgrade/downgrade)
- `alembic upgrade head` — pending migrations apply
- Model badlo → `alembic revision --autogenerate` → review → `upgrade head`
- Prod mein `AUTO_CREATE_TABLES=false` — ab Alembic schema ka malik

---

## 6. CI/CD — Concepts

- CI = har push par auto test/scan — bug jaldi pakda jaye
- CD = test pass ho to build + deploy bhi khud
- Pipeline = test → build → push → deploy
- GitHub Actions = YAML file (`.github/workflows/ci.yml`)
- Workflow / Job / Step / Runner (ubuntu-latest) / Trigger (`on:`)
- Secrets = GitHub mein encrypted (YAML mein kabhi nahi)
- `needs:` = agla job tabhi jab pichla pass ho

---

## 7. Hamari Pipeline (3 jobs)

- test — install → `pip-audit` (CVE scan) → `bandit` (code scan) → `pytest`
- build-and-push — sirf main par, test pass hone par → image GHCR par, tags: SHA + latest
- deploy — SSH → `compose pull` → `alembic upgrade head` → `up -d` → `image prune`
- Har job `needs:` se bandha — fail ho to aage nahi

---

## 8. Server Changes (systemd → Docker)

- Docker install (`get.docker.com`), `deploy` user ko `docker` group mein
- Phase 1 ki `tracelink` systemd service disable (port 8000 clash na ho)
- Server par `docker-compose.prod.yml` + `.env` (chmod 600)
- prod image prebuilt GHCR se pull (server par build nahi)
- Nginx wahi — ab container (127.0.0.1:8000) ko proxy kare

---

## 9. Secrets (GitHub repo → Settings → Secrets)

- `SSH_HOST`, `SSH_USER`, `SSH_KEY` (deploy ki private key)
- `GITHUB_TOKEN` khud banta (GHCR push)
- Kabhi YAML/code mein nahi

---

## 10. Testing (CI ke liye)

- Unit tests — base62, URL validation (koi DB nahi)
- Integration tests — FastAPI TestClient + SQLite override (Postgres ke baghair, fast)
- Har test fresh schema (drop + create) — leakage na ho
- `pytest` CI mein — fail ho to deploy ruk jaye

---

## 11. Rollback

- Har image par commit SHA tag — kharabi par pichle achhe SHA par wapas
- `latest` par rollback mushkil, SHA par aasan — isi liye dono tag

---

## 12. Flow (ek nazar mein)

```
Dockerfile likho ──> image build ──> compose se app+DB local test
      │
      └─> tests likho (pytest) ──> GitHub par push
                 │
                 └─> Actions pipeline:  test ──> build+push (GHCR) ──> deploy (SSH)
                          │                                                │
                       fail = ruko                         server: pull → migrate → up -d
                                                                   │
                                                          git push = auto live
```

---

## 13. Golden Rules

- `:latest` base image kabhi nahi — exact version pin
- Image mein secret kabhi nahi — runtime par env se
- Container mein root nahi — appuser
- Test pass ke baghair deploy nahi — `needs:`
- SHA tag rakho — rollback aasan
- Schema Alembic se — `create_all` prod mein nahi

---

## 14. Aage kya

- Phase 3 — Redis cache + Nginx load balancing + load testing (k6)
- Phase 4 — Message queue + workers + analytics DB
- Phase 5 — Terraform (IaC) + rate limiting + Prometheus/Grafana
