#!/bin/bash
set -euo pipefail
export LC_ALL=C
shopt -s nullglob

if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "Usage: $0 --dry-run|--apply [backup-directory]" >&2
    exit 1
fi

mode="$1"
default_dir=/opt/grigoryansflowers-staging/backups
backup_dir="${2:-$default_dir}"

if [[ "$mode" != --dry-run && "$mode" != --apply ]]; then
    echo "Invalid retention mode." >&2
    exit 1
fi

if (( EUID == 0 )) && [[ "$backup_dir" != "$default_dir" ]]; then
    echo "Root mode is restricted to the staging backup directory." >&2
    exit 1
fi

[[ -d "$backup_dir" && ! -L "$backup_dir" ]] || {
    echo "Invalid backup directory." >&2
    exit 1
}

cd -- "$backup_dir"
files=()

for file in staging-*.dump; do
    [[ -f "$file" && ! -L "$file" ]] || continue
    [[ "$file" =~ ^staging-[0-9]{8}T[0-9]{6}Z-[a-zA-Z0-9]{6}\.dump$ ]] || continue
    files+=("$file")
done

count=${#files[@]}
keep=3
cutoff=$(date -u -d '14 days ago' +%s)

echo "Finalized backups: $count"

for (( i=0; i<count-keep; i++ )); do
    file="${files[i]}"
    modified=$(stat -c %Y -- "$file")
    if (( modified <= cutoff )); then
        if [[ "$mode" == --apply ]]; then
            echo "Deleting expired backup: $file"
            rm -- "$file"
        else
            echo "Would delete: $file"
        fi
    fi
done

echo "Retention check complete."
