#!/usr/bin/env bash
set -euo pipefail
compose=(docker compose)
if [[ ${AISIRKET_PRODUCTION:-0} == 1 ]]; then
    compose=(bash "$(dirname "$0")/server-compose.sh")
fi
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
"${compose[@]}" exec -T db pg_dump -U aisirket -Fc aisirket > "$scratch"
ln -- "$scratch" "$out"
