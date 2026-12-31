#!/bin/bash
set -euo pipefail

image="${SSH_ORIGINAL_COMMAND:-}"

if [[ "$image" == "id" ]]; then
    exec /usr/bin/id
fi

if [[ ! "$image" =~ ^ghcr\.io/norayrlavandyan/grigoryansflowers@sha256:[a-f0-9]{64}$ ]]; then
    echo "Invalid deployment request."
    exit 1
fi

exec /usr/bin/sudo -n /usr/local/sbin/flowers-deploy "$image"
