# TraceLink — DevOps Learning Project

Ek link shortener (jaise Bitly) jo 5 phases mein ek simple monolith se
scalable, monitored, infrastructure-as-code system tak jayega.

## Folder map

```
tracelink/
├── app/                      # Python (FastAPI) application code
│   ├── static/               # frontend (HTML/CSS/JS) — CSP-safe, no inline script/style
│   ├── security.py           # URL validation, random codes, security-header middleware
│   └── demo_security.py      # intentionally vulnerable lab (only when DEMO_MODE=true)
├── tests/                    # pytest suite (runs in CI, SQLite — no Postgres needed)
├── load-testing/             # k6 scripts (Phase 3 load tests)
├── worker/                   # Phase 4 background worker (queue -> MongoDB)
├── monitoring/               # Phase 5 Prometheus + Grafana config
├── infra/                    # Phase 5 Terraform (Infrastructure as Code)
├── migrations/               # Alembic database migrations
├── security-lab/             # attacker-side HTML/payloads for Phase 1 security exercises
├── deploy/                   # Phase 1 systemd + nginx configs, manual deploy script
├── Dockerfile                # Phase 2 — multi-stage image
├── docker-compose.yml        # Phase 2 — local dev (app + postgres)
├── docker-compose.prod.yml   # Phase 2 — production (prebuilt image from GHCR)
├── .github/workflows/ci.yml  # Phase 2 — CI/CD pipeline
├── guides/
│   ├── phase1/
│   │   ├── 01-concepts-and-code/README.md
│   │   ├── 02-server-deployment/README.md
│   │   ├── 03-web-security/README.md
│   │   └── NOTES.md          # Phase 1 revision notes (heading + bullet flow)
│   ├── phase2/
│   │   ├── 01-docker/README.md
│   │   ├── 02-ci-cd/README.md
│   │   └── NOTES.md          # Phase 2 revision notes
│   ├── phase3/
│   │   ├── 01-caching/README.md
│   │   ├── 02-load-balancing/README.md
│   │   ├── 03-load-testing/README.md
│   │   └── NOTES.md          # Phase 3 revision notes
│   ├── phase4/
│   │   ├── 01-queue/README.md
│   │   ├── 02-workers/README.md
│   │   ├── 03-analytics/README.md
│   │   └── NOTES.md          # Phase 4 revision notes
│   └── phase5/
│       ├── 01-rate-limiting/README.md
│       ├── 02-observability/README.md
│       ├── 03-terraform/README.md
│       └── NOTES.md          # Phase 5 revision notes
├── requirements.txt / requirements-dev.txt
├── .env.example              # copy -> .env (real .env kabhi git mein nahi)
└── .gitignore
```

## Phases

| Phase | Kya seekhoge | Status |
|-------|--------------|--------|
| 1 | Monolith, PostgreSQL, Linux VPS, SSH, firewall, systemd, Nginx, SSL, web security | ✅ complete |
| 2 | Docker, docker compose, Alembic, GitHub Actions CI/CD | ✅ complete |
| 3 | Redis caching, Nginx load balancing, load testing (k6) | ✅ complete |
| 4 | Message queue (Redis), background workers, MongoDB analytics | ✅ complete |
| 5 | Rate limiting (Redis), Prometheus + Grafana, Terraform IaC | ✅ complete |

Guides ko number ke order mein parho. Har phase ka `NOTES.md` quick revision ke liye.

**Poora 5-phase project mukammal** — monolith se scalable, automated, monitored, code-se-banne-wali infrastructure tak.
