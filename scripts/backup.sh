#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 ]]; then
    echo "Kullanım: bash scripts/backup.sh çıktı.dump" >&2
    exit 2
fi
umask 077
out=$1
if [[ -e "$out" ]]; then
    echo "Yedek dosyası zaten var." >&2
    exit 2
fi
scratch=$(mktemp "${out}.XXXXXX")
trap 'rm -f -- "$scratch"' EXIT
docker compose exec -T db pg_dump -U aisirket -Fc aisirket > "$scratch"
ln -- "$scratch" "$out"
