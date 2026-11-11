#!/usr/bin/env bash
# Manual redeploy — run ON THE SERVER as the deploy user:
#   bash ~/tracelink/deploy/deploy.sh
# Phase 2 replaces this with GitHub Actions.

set -euo pipefail   # e = stop on error, u = unset var is error, pipefail = errors inside pipes count

APP_DIR="$HOME/tracelink"
cd "$APP_DIR"

echo "==> Pulling latest code"
git pull --ff-only

echo "==> Installing dependencies"
source .venv/bin/activate
pip install -r requirements.txt --quiet

echo "==> Restarting service"
sudo systemctl restart tracelink

echo "==> Health check"
sleep 2
curl -fsS http://127.0.0.1:8000/health && echo
echo "==> Deploy complete"
