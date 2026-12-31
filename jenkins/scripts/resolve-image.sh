#!/bin/sh

set -eu

REPO="norayrlavandyan/grigoryansflowers"
COMMIT="${1:?Commit SHA is required}"
REGISTRY="https://ghcr.io/v2/$REPO"

printf '%s\n' "$COMMIT" | grep -Eq '^[0-9a-f]{40}$'

TEMP_DIR=$(mktemp -d)
trap 'rm -rf -- "$TEMP_DIR"' EXIT

# 1. Request anonymous pull token
AUTH=$(curl -fsS --max-time 30 \
    --get https://ghcr.io/token \
    --data-urlencode "service=ghcr.io" \
    --data-urlencode "scope=repository:$REPO:pull")

TOKEN=$(printf '%s' "$AUTH" | jq -er '.token')

# 2. Download image manifest
curl -fsS --max-time 30 \
    -H "Authorization: Bearer $TOKEN" \
    -H "Accept: application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json" \
    -D "$TEMP_DIR/headers" \
    -o "$TEMP_DIR/manifest.json" \
    "$REGISTRY/manifests/$COMMIT"

# 3. Verify manifest digest
DIGEST=$(awk 'tolower($1)=="docker-content-digest:" {print $2; exit}' \
    "$TEMP_DIR/headers" | tr -d '[:space:]')

ACTUAL_DIGEST="sha256:$(sha256sum "$TEMP_DIR/manifest.json" | awk '{print $1}')"

test "$DIGEST" = "$ACTUAL_DIGEST"

# 4. Download image configuration
CONFIG_DIGEST=$(jq -er '.config.digest' "$TEMP_DIR/manifest.json")

printf '%s\n' "$CONFIG_DIGEST" | grep -Eq '^sha256:[0-9a-f]{64}$'

curl -fsSL --max-time 60 \
    --proto-redir '=https' \
    -H "Authorization: Bearer $TOKEN" \
    -o "$TEMP_DIR/config.json" \
    "$REGISTRY/blobs/$CONFIG_DIGEST"

test "$CONFIG_DIGEST" = "sha256:$(sha256sum "$TEMP_DIR/config.json" | awk '{print $1}')"

# 5. Verify commit metadata
REVISION=$(jq -er \
    '.config.Labels["org.opencontainers.image.revision"]' \
    "$TEMP_DIR/config.json")

if [ "$REVISION" != "$COMMIT" ]; then
    echo "Image revision does not match release commit." >&2
    exit 1
fi

# 6. Return image reference
printf 'ghcr.io/%s@%s\n' "$REPO" "$DIGEST"
