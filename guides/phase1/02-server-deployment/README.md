# Phase 1 — Part B: VPS par Deployment

Is part ke aakhir mein TraceLink ek asli Linux server par 24/7 chalegi, Nginx ke peeche,
firewall ke saath, aur (agar domain ho) HTTPS par.

**Assumptions:** Ubuntu 24.04 VPS (Hostinger ya koi bhi), tumhare paas root password / IP hai,
laptop Windows hai (PowerShell). Linux/Mac par commands same hain.

Jahan `YOUR_SERVER_IP` likha hai wahan apna IP daalo, jahan `tracelink.example.com` hai wahan apna domain.

---

## Step 0 — VPS kya hai, aur hum kya banane ja rahe hain

VPS = ek virtual computer jo data center mein 24/7 chalta hai, public IP ke saath.
Tum apne laptop se **SSH** ke zariye usmein commands chalate ho.

Final architecture:

```
Internet  ->  :80/:443  Nginx (reverse proxy)  ->  127.0.0.1:8000  uvicorn (TraceLink)  ->  PostgreSQL (localhost)
                 ^
             firewall (ufw): sirf 22, 80, 443 khule
```

Teen alag "layers" kyun?
- **Nginx** bahar ki duniya se baat karta hai: SSL, static files, baad mein load balancing.
- **uvicorn** sirf localhost par sunta hai — bahar se koi seedha app tak nahi pohanch sakta.
- **Postgres** bhi sirf localhost — port 5432 internet par khula nahi.

---

## Step 1 — SSH keys banao (password se login band karne ki tayyari)

**Concept:** SSH key pair = ek *private key* (tumhare laptop par, kabhi share nahi) +
ek *public key* (server par rakhte hain). Password brute-force ho sakta hai, key nahi.

PowerShell mein:
```powershell
ssh-keygen -t ed25519 -C "tracelink-deploy"
```
Enter dabao (default path `C:\Users\<tum>\.ssh\id_ed25519`), passphrase optional (recommended).

Public key dekho:
```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub
```
Yeh ek line `ssh-ed25519 AAAA... tracelink-deploy` — copy kar lo.

Pehli baar root se login (password poochhega — Hostinger panel wala):
```powershell
ssh root@YOUR_SERVER_IP
```
"Are you sure you want to continue connecting?" -> `yes`. Yeh server ka fingerprint tumhare
laptop par save ho raha hai (man-in-the-middle se bachao).

---

## Step 2 — Non-root user banao aur usko sudo do

**Concept:** root har cheez kar sakta hai, ek ghalat command poora server ura sakta hai.
Roz ka kaam ek normal user se karte hain jo zaroorat par `sudo` lagata hai.

Server par (root se):
```bash
adduser deploy            # password set karo, baaqi Enter
usermod -aG sudo deploy   # sudo group mein daalo
```

Apni public key deploy user ko do:
```bash
mkdir -p /home/deploy/.ssh
nano /home/deploy/.ssh/authorized_keys     # apni public key wali line paste karo, Ctrl+O, Enter, Ctrl+X
chmod 700 /home/deploy/.ssh
chmod 600 /home/deploy/.ssh/authorized_keys
chown -R deploy:deploy /home/deploy/.ssh
```
`chmod 700/600` zaroori hai — SSH ghalat permissions wali key file ko ignore kar deta hai.

**Root session band mat karo.** Naya PowerShell kholo aur test karo:
```powershell
ssh deploy@YOUR_SERVER_IP
```
Bina password ke login ho jaye to key kaam kar rahi hai. `sudo whoami` -> `root` aana chahiye.

### Ab root login aur password login band karo
(deploy user se, sudo ke saath)
```bash
sudo nano /etc/ssh/sshd_config
```
Yeh lines dhoondo/set karo:
```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
```
Ubuntu 24.04 mein `/etc/ssh/sshd_config.d/` folder bhi hota hai — wahan koi file
`PasswordAuthentication yes` override kar sakti hai: `grep -r PasswordAuthentication /etc/ssh/sshd_config.d/`.

```bash
sudo systemctl restart ssh
```
Phir **tesri** window se `ssh deploy@YOUR_SERVER_IP` test karo. Chal gaya? Ab purani root window band karo.

---

## Step 3 — Firewall (ufw)

**Concept:** Port = darwaza. Har service ek port par sunti hai (SSH 22, HTTP 80, HTTPS 443,
Postgres 5432). Firewall sirf wo darwaze khula rakhta hai jo zaroori hain.

```bash
sudo ufw default deny incoming     # sab band
sudo ufw default allow outgoing    # server khud bahar jaa sakta hai (apt, pip)
sudo ufw allow OpenSSH             # port 22 — PEHLE yeh, warna khud lock out ho jaoge
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable                    # y
sudo ufw status verbose
```
Dhyan do: 8000 aur 5432 **nahi** khole. uvicorn aur Postgres sirf localhost par rahenge.

---

## Step 4 — System update aur software install

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip postgresql postgresql-contrib nginx git curl
```
- `apt update` = package list refresh, `apt upgrade` = install.
- `python3-venv` virtual environment ke liye (Ubuntu mein alag package hai).

Check:
```bash
python3 --version
systemctl status postgresql --no-pager
systemctl status nginx --no-pager
```
Browser mein `http://YOUR_SERVER_IP` kholo — "Welcome to nginx" dikhega. Port 80 kaam kar raha hai.

---

## Step 5 — PostgreSQL setup

```bash
sudo -u postgres psql
```
```sql
CREATE USER tracelink WITH PASSWORD 'STRONG_PASSWORD_HERE';
CREATE DATABASE tracelink OWNER tracelink;
\q
```
Strong password banao: `openssl rand -base64 24`

Postgres by default sirf `127.0.0.1` par sunta hai — confirm:
```bash
sudo ss -ltnp | grep 5432
```
`127.0.0.1:5432` dikhna chahiye, `0.0.0.0:5432` **nahi**. Yeh bhi security hai: DB internet se
reachable nahi, firewall ke bina bhi.

Test:
```bash
psql "postgresql://tracelink:STRONG_PASSWORD_HERE@localhost:5432/tracelink" -c "SELECT 1;"
```

---

## Step 6 — Code server par lao

**Option A — Git (recommended, Phase 2 isi par chalega):**
Laptop par GitHub repo banao, code push karo (`.env` push nahi hogi — `.gitignore`). Phir server par:
```bash
cd ~
git clone https://github.com/<tumhara-username>/tracelink.git
```
Private repo ho to GitHub par "deploy key" add karni padegi (server par `ssh-keygen` chala kar
public key GitHub repo settings -> Deploy keys mein daalo).

**Option B — SCP (jaldi test ke liye):**
Laptop PowerShell se:
```powershell
scp -r C:\path\to\tracelink deploy@YOUR_SERVER_IP:/home/deploy/
```

Server par:
```bash
cd ~/tracelink
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
```
`.env` mein:
```
DATABASE_URL=postgresql+psycopg://tracelink:STRONG_PASSWORD_HERE@localhost:5432/tracelink
BASE_URL=http://YOUR_SERVER_IP          # ya http://tracelink.example.com
```
`.env` ko sirf owner parh sake:
```bash
chmod 600 .env
```

### Manual test (service banane se pehle)
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Dusri SSH window mein:
```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/shorten -H "Content-Type: application/json" -d '{"long_url":"https://www.google.com"}'
curl -i http://127.0.0.1:8000/1
```
307 mila? Ctrl+C se uvicorn band karo.

Laptop se `http://YOUR_SERVER_IP:8000` kholo — **nahi khulega**. Yahi chahiye: firewall + localhost bind.

---

## Step 7 — systemd service (app hamesha chalti rahe)

**Concept:** Abhi uvicorn tab tak chalta hai jab tak SSH window khuli hai. systemd Linux ka
service manager hai: boot par start, crash par restart, logs collect.

```bash
sudo cp ~/tracelink/deploy/systemd/tracelink.service /etc/systemd/system/
sudo systemctl daemon-reload        # systemd ko nayi file parhne ko bolo
sudo systemctl enable tracelink     # boot par auto-start
sudo systemctl start tracelink
sudo systemctl status tracelink --no-pager
```
`active (running)` dikhna chahiye.

Service file ki ahem lines (`deploy/systemd/tracelink.service` kholo):
- `User=deploy` — root par kabhi nahi
- `EnvironmentFile=.env` — secrets wahi se
- `--host 127.0.0.1` — sirf localhost
- `--workers 2` — 2 processes (CPU cores ke hisaab se badhao)
- `Restart=always` — crash = 3 second baad wapas

Logs:
```bash
sudo journalctl -u tracelink -f          # live (Ctrl+C)
sudo journalctl -u tracelink -n 50       # aakhri 50 lines
```

Crash-test: `sudo pkill -f uvicorn` chalao, 3 second baad `systemctl status tracelink` — wapas running.

---

## Step 8 — Nginx reverse proxy

**Concept:** Reverse proxy = darban. Request pehle Nginx ko aati hai, wo andar uvicorn ko
forward karta hai, jawab wapas bahar deta hai. Faida: SSL yahan, rate limiting yahan,
Phase 3 mein 3 uvicorn instances ke beech load balancing yahan.

```bash
sudo cp ~/tracelink/deploy/nginx/tracelink-proxy.conf /etc/nginx/snippets/
sudo cp ~/tracelink/deploy/nginx/tracelink.conf /etc/nginx/sites-available/tracelink
sudo nano /etc/nginx/sites-available/tracelink     # server_name set karo (domain ya _)
sudo ln -s /etc/nginx/sites-available/tracelink /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default           # "Welcome to nginx" page hatao
sudo nginx -t                                      # config syntax check — HAMESHA pehle
sudo systemctl reload nginx
```
`sites-available` = sab configs, `sites-enabled` = jo chal rahi hain (symlink). Config band karni
ho to symlink hatao, file reh jati hai.

Config ki `proxy_set_header X-Forwarded-For` lines kyun? Bina inke app ko har client `127.0.0.1`
dikhta hai (Nginx ka IP). Phase 4 analytics aur Phase 5 rate limiting ko asli IP chahiye.

Laptop se test:
```powershell
curl -X POST http://YOUR_SERVER_IP/shorten -H "Content-Type: application/json" -d "{\"long_url\": \"https://www.google.com\"}"
curl -i http://YOUR_SERVER_IP/1
```
Ab port 80 par, bina `:8000` ke. Browser mein `http://YOUR_SERVER_IP/1` -> Google.

Nginx logs:
```bash
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

---

## Step 9 — Domain aur HTTPS

### 9.1 Domain hai to
Domain ke DNS mein **A record** banao: `tracelink` (ya `@`) -> `YOUR_SERVER_IP`.
Propagate hone mein 5 min se kuch ghante. Check: `nslookup tracelink.example.com`.

### 9.2 Domain nahi hai to (free hostname trick)
`sslip.io` / `nip.io` koi bhi IP ko hostname bana dete hain, bina registration:
`YOUR_SERVER_IP.sslip.io` (e.g. `203.0.113.10.sslip.io`) seedha tumhare IP par resolve hota hai.
Learning ke liye kaafi hai aur Let's Encrypt is par certificate de deta hai.
Nginx config mein `server_name 203.0.113.10.sslip.io;` likho.

### 9.3 SSL — Let's Encrypt (certbot)
**Concept:** HTTPS = traffic encrypted. Let's Encrypt free certificates deta hai, certbot
automatically Nginx config update aur har 60 din renew karta hai.
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d tracelink.example.com
```
Email do, terms accept, redirect HTTP->HTTPS = **2 (Yes)**.

Check:
```bash
sudo certbot renew --dry-run
sudo cat /etc/nginx/sites-available/tracelink    # dekho certbot ne kya add kiya
```
Ab `.env` mein `BASE_URL=https://tracelink.example.com` karo aur `sudo systemctl restart tracelink`.

HTTPS chal gaya? Ab Nginx config mein `Strict-Transport-Security` wali line uncomment karo (`nginx -t`, `reload`). Wajah 03-web-security guide mein.

Browser: `https://tracelink.example.com/docs` — lock icon ke saath.

---

## Step 10 — Dobara deploy kaise karein (manual workflow)

Code change kiya? Laptop par `git push`, phir server par:
```bash
bash ~/tracelink/deploy/deploy.sh
```
Script: `git pull` -> `pip install` -> `systemctl restart` -> health check.

Mehsoos karo ke yeh kitna manual hai: SSH karo, script chalao, dekho. Phase 2 mein GitHub
Actions yeh sab `git push` par khud karega. **Yahi dard CI/CD ki motivation hai.**

---

## Step 11 — Troubleshooting

| Masla | Wajah | Check |
|-------|-------|-------|
| `502 Bad Gateway` | Nginx chal raha hai, uvicorn nahi | `systemctl status tracelink`, `journalctl -u tracelink -n 50` |
| `Connection refused` on SSH | firewall ne 22 band kiya / sshd down | Hostinger panel ka web console use karo |
| `Permission denied (publickey)` | key galat jagah / permissions | `chmod 700 ~/.ssh`, `chmod 600 authorized_keys`, owner deploy |
| Service `failed` | `.env` missing / DB password galat | `journalctl -u tracelink -n 50` mein Python traceback parho |
| `password authentication failed` | Postgres password | `.env` aur `CREATE USER` wala password match karo |
| certbot fail | DNS abhi propagate nahi hua / port 80 band | `nslookup domain`, `ufw status` |

Golden rule: **pehle logs parho**, phir guess karo.

---

## Verification checklist

- [ ] `ssh deploy@IP` bina password login hota hai; `ssh root@IP` reject hota hai
- [ ] `sudo ufw status` -> sirf 22, 80, 443 allowed
- [ ] `sudo ss -ltnp` -> 8000 aur 5432 sirf `127.0.0.1` par
- [ ] `systemctl status tracelink` -> active; server reboot (`sudo reboot`) ke baad bhi khud start
- [ ] `curl -i http://DOMAIN/1` -> 307 (ya https)
- [ ] `.env` ki permission 600, git mein commit nahi

---

## Exercises

1. `sudo reboot` karo. 1 minute baad bina kuch kiye `curl https://DOMAIN/health` chal jana chahiye. Kyun?
2. Service file mein `--workers 2` ko `--workers 1` karo, `daemon-reload` + `restart` karo. `ps aux | grep uvicorn` mein kya farq aaya? Workers aur Phase 3 ke load balancing ka kya rishta hai?
3. Nginx config mein `proxy_set_header X-Forwarded-For` line comment karo, reload karo, phir app mein (temporarily) `request.client.host` print karo. Kya IP dikhta hai? Wapas enable karo.
4. `sudo ufw deny 80` karo. Site khulti hai? HTTPS khulti hai? Kyun? Wapas `allow 80`.
5. Apne alfaaz mein likho: Nginx, uvicorn, Postgres — teeno alag process kyun hain, ek hi mein kyun nahi?

Sab tick ho jayen to Part C (web attacks aur un se bachao) ke liye ready ho.
