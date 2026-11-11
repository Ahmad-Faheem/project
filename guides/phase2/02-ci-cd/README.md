# Phase 2 — Part B: CI/CD (GitHub Actions)

Phase 1 ka deploy manual tha: SSH karo, `git pull`, `pip install`, restart. Har baar.
CI/CD is poore kaam ko `git push` par **khud** kara deta hai — test, build, deploy.

---

## Step 1 — Concepts

- **CI (Continuous Integration)** = har push par automatically test/scan — bug jaldi pakda jaye.
- **CD (Continuous Delivery/Deployment)** = test pass hon to build + deploy bhi khud ho jaye.
- **Pipeline** = steps ki chain: test → build image → push → deploy.
- **GitHub Actions** = GitHub ka built-in CI. Ek YAML file (`.github/workflows/ci.yml`) sab chalati hai.
- **Workflow / Job / Step** — workflow = poori file; job = ek machine par chalne wala group;
  step = ek command/action.
- **Runner** = woh machine (GitHub ka `ubuntu-latest`) jahan job chalta hai.
- **Trigger (`on:`)** = kab chale (push, pull_request).
- **Secrets** = passwords/keys GitHub mein encrypted (repo → Settings → Secrets) — YAML mein kabhi nahi.
- **`needs:`** = agla job tabhi chale jab pichla pass ho.

---

## Step 2 — Humari pipeline (`.github/workflows/ci.yml`)

Teen job, isi order mein (har agla `needs:` se bandha):

- **test** — har push/PR par:
  - dependencies install
  - `pip-audit` → vulnerable package mile to build **fail** (Phase 1 ka dependency-scan ab auto)
  - `bandit` → hamare code mein security bug scan
  - `pytest` → saare tests
- **build-and-push** — sirf `main` par push, aur sirf test pass hone par:
  - GHCR (GitHub Container Registry) mein login
  - Docker image build + push, do tags: commit **SHA** (exact version) aur `latest`
- **deploy** — build ke baad:
  - SSH se server par
  - `docker compose pull` → nayi image
  - `alembic upgrade head` → DB migrations
  - `up -d` → naya container chalu, purana replace
  - `docker image prune` → purani images saaf

---

## Step 3 — GitHub repo tayyar karo

- Code GitHub par push karo (`.env` push nahi hoti — `.gitignore`).
- `git init`, `git add .`, `git commit -m "phase 1+2"`, GitHub par repo bana kar `git push`.
- Push hote hi Actions tab mein pipeline chalti dikhegi (abhi deploy fail hoga — secrets baaqi).

---

## Step 4 — Secrets set karo

Repo → Settings → Secrets and variables → Actions → New repository secret:

- `SSH_HOST` — server IP
- `SSH_USER` — `deploy`
- `SSH_KEY` — deploy user ki **private** SSH key (poori file content)

`GITHUB_TOKEN` khud banta hai (GHCR push ke liye) — kuch karne ki zaroorat nahi.

---

## Step 5 — Server ko Docker ke liye tayyar karo

Phase 1 ka server systemd par tha. Ab Docker chahiye:

```bash
# server par (deploy user)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker deploy        # deploy bina sudo docker chala sake (re-login)
```
- Phase 1 ki `tracelink` systemd service band karo (`sudo systemctl disable --now tracelink`) —
  warna dono port 8000 maangenge.
- Server par `~/tracelink/` mein `docker-compose.prod.yml` aur ek `.env` rakho
  (`POSTGRES_*`, `BASE_URL`). `.env` `chmod 600`.
- `docker-compose.prod.yml` mein `image: ghcr.io/USERNAME/tracelink:latest` ko apne username se badlo.
- GHCR private ho to server par ek dafa login: `docker login ghcr.io` (GitHub PAT se).
- Nginx wahi rehta hai — ab `127.0.0.1:8000` par chal rahe container ko proxy karta hai.

---

## Step 6 — Pura cycle chalao

1. Code mein chhoti tabdeeli karo (jaise `/health` ka response).
2. `git commit` + `git push origin main`.
3. GitHub → Actions tab → pipeline live dekho: test → build → deploy.
4. Green hone par server par `curl https://DOMAIN/health` — nayi tabdeeli live.

Yeh woh lamha hai jahan Phase 1 ka dard khatam: ab sirf `push`, baaqi sab khud.

---

## Step 7 — Rollback (jab deploy kharab ho)

- Har image par commit SHA tag hai. Kharabi par pichle achhe SHA par wapas:
  ```bash
  docker compose -f docker-compose.prod.yml pull   # ya specific tag
  # prod compose mein image tag ko pichle SHA par set kar ke:
  docker compose -f docker-compose.prod.yml up -d
  ```
- Isi liye `latest` ke saath SHA tag bhi rakha — `latest` par rollback mushkil, SHA par aasan.

---

## Verification checklist

- [ ] `git push` par Actions pipeline khud chalti hai
- [ ] `pip-audit`/`bandit`/`pytest` fail hon to build ruk jata hai (deploy nahi hota)
- [ ] image GHCR mein SHA + latest tag ke saath push hoti hai
- [ ] deploy ke baad nayi tabdeeli server par live
- [ ] test fail kar ke dekho (ek test tod do) — pipeline deploy tak nahi pohanchti

---

## Exercises

1. Ek test jaan-boojh kar tod do, push karo. Pipeline kis job par ruki? Deploy hua? Theek kar do.
2. `requirements.txt` mein koi purana vulnerable version daalo — `pip-audit` kya karta hai?
3. `ci.yml` mein `deploy` job ka `needs: build-and-push` hata do (mat push karo) — socho kya
   masla ho sakta hai agar deploy test se pehle chale?
4. Ek commit ka SHA image GHCR par dekho. Rollback kaise karoge sirf us SHA par?
5. Apne alfaaz: CI aur CD mein farq? "works on my machine" problem Docker + CI kaise khatam karta hai?

Yeh chal jaye to Phase 2 mukammal. Phase 3 (Redis cache + Nginx load balancing + load testing) agla.
