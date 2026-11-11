# Phase 5 — Part C: Infrastructure as Code (Terraform)

Phase 1 mein server haath se banaya: dashboard par click, SSH, `apt install`. Masla: dobara
banana ho to sab yaad kar ke dohraao; galti ka darr; koi record nahi. **Terraform** se
infrastructure ek code file ban jati hai — `apply` banata hai, `destroy` mita deta hai,
git mein version hoti hai.

---

## Step 1 — Concepts

- **IaC (Infrastructure as Code)** = servers/firewall/network ko code se declare karna
- **Declarative** = tum "kya chahiye" likhte ho (1 server, yeh firewall); Terraform "kaise" khud kare
- **Provider** = kis cloud se baat (DigitalOcean, AWS, Azure...) — plugin
- **Resource** = ek cheez jo banani hai (droplet, firewall, ssh key)
- **Variable** = dobara-use hone wali value (token, region) — secrets yahan, code mein nahi
- **State file** (`terraform.tfstate`) = Terraform ka record ke abhi kya bana hua hai
  (isme secrets ho sakte — git mein **kabhi nahi**)
- **Plan / Apply / Destroy** = dekho kya hoga / banao / mita do
- **cloud-init** = server ke pehle boot par chalne wala script (Docker install) — Phase 1 ke
  manual `apt install` ki jagah

---

## Step 2 — Hamari files (`infra/`)

- `main.tf` — provider + ssh key + droplet (cloud-init se Docker) + firewall (sirf 22/80/443)
- `variables.tf` — do_token, ssh key path, region, size
- `outputs.tf` — ban-ne ke baad server IP + ssh command print
- `terraform.tfvars.example` — copy → `terraform.tfvars`, apna token daalo (commit NA karo)
- `.gitignore` — state aur tfvars commit se roke

> Note: yeh example **DigitalOcean** ke liye hai (sab se aam Terraform tutorial cloud).
> Hostinger ka official Terraform provider nahi — agar Hostinger par ho to yeh concept seekhne
> ke liye parho; cloud-init script kisi bhi Ubuntu box par Docker host banata hai.

---

## Step 3 — Chalao (DigitalOcean example)

```bash
# Terraform install: terraform.io/downloads
cd infra
cp terraform.tfvars.example terraform.tfvars   # apna DO token + ssh key path daalo

terraform init      # provider download (ek dafa)
terraform plan      # kya banega — dekho, kuch banta nahi abhi
terraform apply     # "yes" → server + firewall ban jate hain
terraform output    # server_ip + ssh command
```
`apply` ke baad server tayyar, Docker installed. Phir Phase 2 wala `docker-compose.prod.yml`
+ `.env` upload kar ke `docker compose up -d` (ya CI/CD deploy chala do).

Mita do (paisa bachao):
```bash
terraform destroy   # sab kuch delete
```

---

## Step 4 — State ko samjho

- `terraform.tfstate` Terraform ka "memory" hai. Dobara `apply` par wo state aur code compare
  kar ke sirf **farq** lagata hai (idempotent).
- Team mein state **remote** rakhte hain (S3/Terraform Cloud) taake sab ek state share karein.
- State mein secrets ho sakte — is liye `.gitignore` mein, aur encrypt-at-rest remote backend.

---

## Step 5 — Pura picture (Phase 1 → ab)

```
Phase 1: haath se server banaya (click + SSH + apt)
   ↓
Phase 5: terraform apply → server + firewall + docker (code se, dobara-able)
   ↓
docker-compose.prod.yml → app + db + redis + mongo + worker + lb (code se)
   ↓
CI/CD (Phase 2) → git push par build + deploy
   ↓
Prometheus + Grafana → sab kuch monitored
```
Ab poori infrastructure + app + pipeline + monitoring — sab code mein. Yahi "production-grade".

---

## Verification checklist

- [ ] `terraform plan` saaf chalta (token sahi)
- [ ] `terraform apply` server banata; `output` IP deta
- [ ] us IP par `ssh deploy@IP` chalta (cloud-init ne user+key set kiya)
- [ ] firewall sirf 22/80/443 khulta
- [ ] `terraform destroy` sab mita deta
- [ ] `terraform.tfstate` aur `terraform.tfvars` git mein nahi

---

## Exercises

1. `terraform plan` chala kar output parho — kitni cheezein "will be created"?
2. `droplet_size` variable badlo, `plan` dekho — Terraform replace karega ya update? Kyun?
3. `apply` ke baad `main.tf` mein firewall se port 80 hata do, `plan` → kya dikhata hai?
4. State file kholo (parho, edit nahi) — kaun si sensitive cheez dikhti? Is liye git se bahar kyun?
5. Apne alfaaz: declarative (Terraform) aur imperative (bash script) mein farq? IaC ke 3 faide?

Yeh chal jaye to **poora 5-phase project mukammal** — monolith se le kar scalable, automated,
monitored, code-se-banne-wali infrastructure tak. Mubarak ho.
