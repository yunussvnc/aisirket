#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
env_file=${AISIRKET_ENV_FILE:-/etc/aisirket/production.env}
files=(-f compose.yaml -f infra/compose.production.yaml)
if [[ ${AISIRKET_META_PUBLIC:-0} == 1 ]]; then
    files+=(-f infra/compose.meta-public.yaml)
fi
env_files=(--env-file "$env_file")
case "${AISIRKET_TARGET:-standard}" in
    standard) project=${AISIRKET_PROJECT:-aisirket-prod} ;;
    oracle)
        project=${AISIRKET_PROJECT:-aisirket-oracle}
        files+=(-f infra/compose.oracle.yaml)
        release_file=${AISIRKET_RELEASE_FILE:-/var/lib/aisirket/oracle-release.env}
        if [[ -f "$release_file" ]]; then
            env_files+=(--env-file "$release_file")
        fi
        ;;
    *) echo "Bilinmeyen dağıtım hedefi." >&2; exit 2 ;;
esac
if [[ ${AISIRKET_CLOUD_CA:-0} == 1 ]]; then
    files+=(-f infra/compose.cloud.yaml)
fi
evren_file=${AISIRKET_EVREN_ENV_FILE:-/etc/aisirket/evren.env}
evren_worker=${AISIRKET_EVREN_WORKER:-auto}
if [[ "$evren_worker" == 1 || (
    "$evren_worker" == auto && ${AISIRKET_TARGET:-standard} == oracle && -f "$evren_file"
) ]]; then
    if [[ ! -f "$evren_file" || -L "$evren_file" || "$evren_file" -ef "$env_file" ]] ||
       [[ $(stat -c '%u:%g:%a' "$evren_file") != 0:1000:640 ]]; then
        echo "EVREN dosyası ayrı bir root:1000 0640 dosyası olmalı." >&2
        exit 2
    fi
    files+=(-f infra/compose.evren.yaml)
    export AISIRKET_EVREN_ENV_FILE="$evren_file"
fi
exec docker compose --project-name "$project" "${env_files[@]}" "${files[@]}" "$@"
