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

previous_image=$(sed -n 's/^RELEASE_IMAGE=//p' .env)

if [[ ! "$previous_image" =~ ^ghcr\.io/norayrlavandyan/grigoryansflowers@sha256:[a-f0-9]{64}$ ]]; then
    echo "Invalid previous release image." >&2
    exit 1
fi

running_release=$(/usr/bin/docker inspect \
    --format '{{.Config.Image}} {{.State.Status}}' \
    flowers-staging-app-1)

if [[ "$running_release" != "$previous_image running" ]]; then
    echo "Running release does not match saved release." >&2
    exit 1
fi

/usr/bin/docker image inspect "$previous_image" > /dev/null

if ! status=$(curl -fsS --max-time 5 -o /dev/null \
    -w '%{http_code}' http://127.0.0.1:8096/) || [[ "$status" != "200" ]]; then
    echo "Previous release is not healthy." >&2
    exit 1
fi

echo "Previous release: $previous_image"

export RELEASE_IMAGE="$image"

compose=(/usr/bin/docker compose
    -p flowers-staging
    -f compose.staging.yaml
    --env-file .env)

echo "Pulling release image..."
"${compose[@]}" pull app

echo "Checking database..."
"${compose[@]}" up -d --wait --pull never db

echo "Checking database migration compatibility..."

if ! "${compose[@]}" run --rm -T --no-deps --pull never \
    app python manage.py migrate --check < /dev/null; then
    echo "Migration required or migration check failed. Deployment stopped." >&2
    exit 1
fi

echo "Creating pre-deployment database backup..."
/usr/local/sbin/flowers-backup

wait_for_health() {
    local expected_image="$1"
    local attempt current status

    for ((attempt=1; attempt<=15; attempt++)); do
        if current=$(/usr/bin/docker inspect \
            --format '{{.Config.Image}} {{.State.Status}}' \
            flowers-staging-app-1 2>/dev/null) &&
            [[ "$current" == "$expected_image running" ]] &&
            status=$(curl -fsS --max-time 5 -o /dev/null \
                -w '%{http_code}' http://127.0.0.1:8096/) &&
            [[ "$status" == "200" ]]; then
            return 0
        fi
        sleep 2
    done
    return 1
}

fail_deployment() {
    echo "$1" >&2
    echo "Rolling back to: $previous_image" >&2
    export RELEASE_IMAGE="$previous_image"

    if "${compose[@]}" up -d --no-build --pull never \
        --no-deps --force-recreate app &&
        "${compose[@]}" up -d --no-build --pull never \
        --no-deps --force-recreate nginx &&
        wait_for_health "$previous_image"; then
        echo "Rollback successful. Deployment failed." >&2
    else
        echo "Rollback failed. Manual intervention required." >&2
    fi

    exit 1
}

tmp_env=$(mktemp .env.XXXXXX)
trap 'rm -f -- "$tmp_env"' EXIT
sed "s|^RELEASE_IMAGE=.*|RELEASE_IMAGE=$image|" .env > "$tmp_env"

echo "Stopping staging application..."
if ! "${compose[@]}" stop nginx app; then
    fail_deployment "Failed to stop staging application."
fi

echo "Starting application..."
if ! "${compose[@]}" up -d --no-build --pull never --no-deps app nginx; then
    fail_deployment "Failed to start new release."
fi

echo "Checking application..."
if ! wait_for_health "$image"; then
    fail_deployment "New release health check failed."
fi

if ! mv -T -- "$tmp_env" .env; then
    fail_deployment "Failed to save new release."
fi

echo "Deployment successful."
