#!/bin/bash
set -euo pipefail
umask 077

image="${1:-}"

if [[ $# -ne 1 || ! "$image" =~ ^ghcr\.io/norayrlavandyan/grigoryansflowers@sha256:[a-f0-9]{64}$ ]]; then
    echo "Invalid release image."
    exit 1
fi

cd /opt/grigoryansflowers-staging

exec 9>.deploy.lock
flock -n 9 || {
    echo "Another deployment is running."
    exit 1
}

export RELEASE_IMAGE="$image"

compose=(/usr/bin/docker compose
    -p flowers-staging
    -f compose.staging.yaml
    --env-file .env)

echo "Pulling release image..."
"${compose[@]}" pull app

echo "Checking database..."
"${compose[@]}" up -d --wait --pull never db

echo "Creating pre-deployment database backup..."
/usr/local/sbin/flowers-backup

echo "Stopping staging application..."
"${compose[@]}" stop nginx app

echo "Running database migrations..."
"${compose[@]}" run --rm -T --no-deps \
    app python manage.py migrate --noinput

echo "Starting application..."
"${compose[@]}" up -d --no-build --pull never app nginx

echo "Checking application..."

for attempt in $(seq 1 15); do
    status=$(curl -s --max-time 5 -o /dev/null \
        -w '%{http_code}' http://127.0.0.1:8096/ || true)

    if [[ "$status" == "200" ]]; then
        tmp_env=$(mktemp .env.XXXXXX)
        trap 'rm -f "$tmp_env"' EXIT

        sed "s|^RELEASE_IMAGE=.*|RELEASE_IMAGE=$image|" \
            .env > "$tmp_env"

        mv "$tmp_env" .env

        echo "Deployment successful."
        exit 0
    fi

    sleep 2
done

echo "Health check failed."
exit 1
