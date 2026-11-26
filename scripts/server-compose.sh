#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
env_file=${AISIRKET_ENV_FILE:-/etc/aisirket/production.env}
files=(-f compose.yaml -f infra/compose.production.yaml)
case "${AISIRKET_TARGET:-standard}" in
    standard) project=${AISIRKET_PROJECT:-aisirket-prod} ;;
    oracle)
        project=${AISIRKET_PROJECT:-aisirket-oracle}
        files+=(-f infra/compose.oracle.yaml)
        ;;
    *) echo "Bilinmeyen dağıtım hedefi." >&2; exit 2 ;;
esac
if [[ ${AISIRKET_CLOUD_CA:-0} == 1 ]]; then
    files+=(-f infra/compose.cloud.yaml)
fi
if [[ ${AISIRKET_EVREN_WORKER:-0} == 1 ]]; then
    files+=(-f infra/compose.evren.yaml)
    export AISIRKET_EVREN_ENV_FILE="$env_file"
fi
exec docker compose --project-name "$project" --env-file "$env_file" "${files[@]}" "$@"
