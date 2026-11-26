#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 || ! -f "$1" ]]; then
    echo "Kullanım: bash scripts/restore-check.sh yedek.dump" >&2
    exit 2
fi
name="aisirket_restore_check_${BASHPID}"
docker compose exec -T db createdb -U aisirket "$name"
trap 'docker compose exec -T db dropdb -U aisirket "$name"' EXIT
docker compose exec -T db pg_restore -U aisirket --exit-on-error -d "$name" < "$1"
docker compose exec -T db psql -U aisirket -d "$name" -Atc 'select count(*) from employees'
