#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -m) == aarch64 && ${1:-} =~ ^[a-f0-9]{40}$ ]]
export VALIDATION_IMAGE="aisirket-web:oracle-$1"
root=$PWD
project="aisirket-candidate-$$"
network="$project-test"
database="$project-db"
before=$(docker ps --filter label=com.docker.compose.project=aisirket-oracle --format '{{.ID}} {{.Image}}')
config_before=$(sha256sum /etc/aisirket/production.env /etc/aisirket/evren.env /var/lib/aisirket/oracle-release.env)
cleanup() {
    code=$?
    trap - EXIT
    docker compose -p "$project" -f compose.yaml -f candidate.yaml down -v >/dev/null 2>&1 || true
    docker rm -f "$database" >/dev/null 2>&1 || true
    docker network rm "$network" >/dev/null 2>&1 || true
    test "$before" = "$(docker ps --filter label=com.docker.compose.project=aisirket-oracle --format '{{.ID}} {{.Image}}')" || code=1
    test "$config_before" = "$(sha256sum /etc/aisirket/production.env /etc/aisirket/evren.env /var/lib/aisirket/oracle-release.env)" || code=1
    curl -fsS --max-time 10 --cacert /etc/aisirket/tunnel.pem https://localhost:8443/health || code=1
    echo; exit "$code"
}
trap cleanup EXIT
docker build --label "org.opencontainers.image.revision=$1" -t "$VALIDATION_IMAGE" .
test "$(docker image inspect "$VALIDATION_IMAGE" --format '{{.Os}}/{{.Architecture}}')" = linux/arm64
docker network create --internal "$network" >/dev/null
password=$(openssl rand -hex 24)
docker run --pull=never -d --rm --name "$database" --network "$network" --tmpfs /var/lib/postgresql/data -e POSTGRES_USER=aisirket -e POSTGRES_PASSWORD="$password" -e POSTGRES_DB=postgres postgres:17 >/dev/null
for attempt in $(seq 1 30); do docker exec "$database" pg_isready -U aisirket -d postgres >/dev/null 2>&1 && break; sleep 1; done
docker run --rm --network "$network" -v "$root:/app:ro" -e PYTHONDONTWRITEBYTECODE=1 -e TEST_DATABASE_URL="postgresql+psycopg://aisirket:$password@$database/postgres" "$VALIDATION_IMAGE" python -m pytest -q -p no:cacheprovider
docker run --rm --network none -v "$root:/app:ro" "$VALIDATION_IMAGE" ruff check --no-cache .
docker run --rm --network none -v "$root:/app:ro" "$VALIDATION_IMAGE" mypy --cache-dir /tmp/mypy backend
# Existing production smoke uses Python to invoke Docker. Bind only the CLI,
# its plugins and socket; all Compose projects and env files are disposable.
mkdir -p .venv/bin
cat > .venv/bin/python <<'PYWRAPPER'
#!/usr/bin/env bash
set -euo pipefail
args=(-v /usr/bin/docker:/usr/bin/docker:ro -v /var/run/docker.sock:/var/run/docker.sock)
for path in /usr/libexec/docker /usr/lib/docker; do
    if [[ -d "$path" ]]; then args+=(-v "$path:$path:ro"); fi
done
exec docker run --rm -i --user 0 --network host "${args[@]}" -v "$PWD:$PWD" -v /tmp:/tmp -w "$PWD" -e TRIAL_DIR -e AISIRKET_TARGET -e ORACLE_APP_IMAGE -e VALIDATION_IMAGE -e AISIRKET_ENV_FILE -e AISIRKET_PROJECT -e AISIRKET_PRODUCTION -e AISIRKET_RELEASE_FILE -e AISIRKET_EVREN_ENV_FILE -e TEST_HTTPS_URL "$VALIDATION_IMAGE" python "$@"
PYWRAPPER
chmod +x .venv/bin/python
AISIRKET_TARGET=oracle ORACLE_APP_IMAGE="$VALIDATION_IMAGE" bash tests/server-smoke.sh
python3 - <<'SETUP'
import secrets
from pathlib import Path
Path('.env').write_text('BOSS_PASSWORD='+secrets.token_urlsafe(24)+'\nSESSION_KEY='+secrets.token_urlsafe(48)+'\nEVREN_ENABLED=false\nPAID_API_ENABLED=false\nSERPAPI_ENABLED=0\n')
SETUP
cat > candidate.yaml <<'COMPOSE'
services:
  web:
    image: ${VALIDATION_IMAGE}
    build: !reset null
    ports: !override ["127.0.0.1::8000"]
  worker:
    image: ${VALIDATION_IMAGE}
COMPOSE
docker compose -p "$project" -f compose.yaml -f candidate.yaml up -d --no-build --wait --wait-timeout 120
export BASE_URL="http://$(docker compose -p "$project" -f compose.yaml -f candidate.yaml port web 8000)"
docker run --rm --network host -v "$root:$root" -w "$root" -e BASE_URL -e PLAYWRIGHT_BROWSERS_PATH=/ms-playwright mcr.microsoft.com/playwright:v1.57.0-noble bash -ec 'npm install --prefix /tmp/pw --no-save playwright@1.57.0 >/dev/null; NODE_PATH=/tmp/pw/node_modules node tests/browser-smoke.cjs'
mkdir -p candidate-bundle
docker save "$VALIDATION_IMAGE" | gzip -1 > candidate-bundle/image.tar.gz
printf '%s\n' "$1" > candidate-bundle/COMMIT
(cd candidate-bundle && sha256sum image.tar.gz COMMIT > SHA256SUMS)
printf 'CANDIDATE ONLY: main merge and production approval pending. No main provenance.\n' > candidate-bundle/STATUS
tar -czf candidate-bundle.tar.gz candidate-bundle
sha256sum candidate-bundle.tar.gz
echo 'NATIVE_ARM64_BACKEND_FRONTEND_PLAYWRIGHT_PRODUCTION_TESTS=PASS'
