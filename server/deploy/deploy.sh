#!/usr/bin/env bash
# Deploy VAPACOACH from local checkout to ubuntu@130.162.194.39:/opt/vapacoach
# Usage: ./server/deploy/deploy.sh
#
# Idempotent: rsyncs frontend + Django source, normalises ownership to www-data,
# runs migrate + collectstatic, restarts gunicorn, reloads nginx.

set -euo pipefail

HOST="ubuntu@130.162.194.39"
KEY="$HOME/KEYS/ssh-key-jayce66.key"
LOCAL="$(cd "$(dirname "$0")/../.." && pwd)"
REMOTE="/opt/vapacoach"
SSH="ssh -i $KEY"

echo "▸ Sync frontend (root, css/, js/, images/) → $HOST:$REMOTE"
rsync -rlD --delete-after \
  --rsync-path='sudo rsync' \
  --chown=www-data:www-data \
  -e "$SSH" \
  --include='/index.html' \
  --include='/css/***' \
  --include='/js/***' \
  --include='/images/***' \
  --exclude='*' \
  "$LOCAL/" "$HOST:$REMOTE/"

echo "▸ Sync Django source (server/) → $HOST:$REMOTE/server/"
rsync -rlD \
  --rsync-path='sudo rsync' \
  --chown=www-data:www-data \
  --exclude='__pycache__' \
  --exclude='db.sqlite3' \
  --exclude='media' \
  --exclude='staticfiles' \
  --exclude='.venv' \
  -e "$SSH" \
  "$LOCAL/server/" "$HOST:$REMOTE/server/"

echo "▸ Normalise ownership + permissions"
$SSH "$HOST" "sudo chown -R www-data:www-data $REMOTE && sudo find $REMOTE/server -type d -exec chmod 0755 {} +"

echo "▸ pip install (if requirements changed)"
$SSH "$HOST" "sudo $REMOTE/.venv/bin/pip install -q -r $REMOTE/server/requirements.txt 2>&1 | tail -3"

echo "▸ migrate + collectstatic"
$SSH "$HOST" "cd $REMOTE/server && sudo VAPA_SECRET_FILE=/etc/vapa/secret_key $REMOTE/.venv/bin/python manage.py migrate --noinput | tail -5"
$SSH "$HOST" "cd $REMOTE/server && sudo VAPA_SECRET_FILE=/etc/vapa/secret_key $REMOTE/.venv/bin/python manage.py collectstatic --noinput 2>&1 | tail -2"

echo "▸ Restart gunicorn, reload nginx"
$SSH "$HOST" "sudo systemctl restart vapacoach.service && sudo systemctl reload nginx && sleep 1 && sudo systemctl is-active vapacoach.service"

echo "▸ Smoke test"
for path in '/' '/members/login/' '/admin/login/' '/api/files/public/' '/css/styles.css' '/css/vapa.css' '/files/8/'; do
  code=$(curl -ks -o /dev/null -w '%{http_code}' "https://vapacoach.au${path}")
  printf '  %-32s %s\n' "$path" "$code"
done

echo "✓ Deploy complete"
