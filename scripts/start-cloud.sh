#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
if [[ ! -e .env ]]; then
    (
        set -o noclobber
        python3 -c 'import secrets; print("BOSS_PASSWORD="+secrets.token_urlsafe(24)); print("SESSION_KEY="+secrets.token_urlsafe(48))' > .env
    )
fi
docker compose -f compose.yaml -f infra/compose.cloud.yaml up -d --build --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8000/health
