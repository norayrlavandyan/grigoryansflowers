#!/bin/bash
set -euo pipefail
umask 077

if [[ $# -ne 0 || $EUID -ne 0 ]]; then
    echo "Run as root without arguments." >&2
    exit 1
fi

cd /opt/grigoryansflowers-staging
install -d -o root -g root -m 700 backups

exec 8>backups/.backup.lock
flock -n 8 || {
    echo "Another backup is running." >&2
    exit 1
}

compose=(/usr/bin/docker compose
    -p flowers-staging
    -f compose.staging.yaml
    --env-file .env)

tmp=$(mktemp "backups/staging-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
trap 'rm -f -- "$tmp"' EXIT

echo "Creating database backup..."

"${compose[@]}" exec -T db pg_dump \
    -U flowers_staging -d flowers_staging -Fc < /dev/null > "$tmp"

echo "Checking backup archive..."

test -s "$tmp"

"${compose[@]}" exec -T db pg_restore --list < "$tmp" > /dev/null

mv -- "$tmp" "$tmp.dump"

echo "Backup created successfully."
ls -lh "$tmp.dump"

echo "Applying backup retention policy..."

if ! /usr/local/sbin/flowers-backup-retention --apply; then
    echo "Warning: backup retention failed." >&2
fi
