#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
local_trial=$(mktemp -d)
export AISIRKET_ENV_FILE="$local_trial/production.env"
export AISIRKET_PROJECT="aisirket-check-${BASHPID}"
export AISIRKET_PRODUCTION=1
export AISIRKET_RELEASE_FILE="$local_trial/oracle-release.env"
stack=(bash scripts/server-compose.sh)
cleanup() {
    "${stack[@]}" down -v >/dev/null 2>&1 || true
    rm -f -- "$local_trial/"{production.env,cert.pem,key.pem,db.dump,oracle-release.env,oracle-release.env.previous,oracle-release.env.activate,openssl.log,legacy.env,evren.env}
    rmdir "$local_trial"
}
trap cleanup EXIT
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost \
    -addext subjectAltName=DNS:localhost -keyout "$local_trial/key.pem" -out "$local_trial/cert.pem" \
    2>"$local_trial/openssl.log" || { cat "$local_trial/openssl.log" >&2; exit 1; }
export TRIAL_DIR="$local_trial"
.venv/bin/python - <<'PY' > "$AISIRKET_ENV_FILE"
import os
import secrets
from pathlib import Path

root = Path(os.environ["TRIAL_DIR"])
password = secrets.token_urlsafe(24)
print(f"POSTGRES_PASSWORD={password}")
print(f"DATABASE_URL=postgresql+psycopg://aisirket:{password}@db/aisirket")
print("BOSS_PASSWORD=" + secrets.token_urlsafe(24))
print("SESSION_KEY=" + secrets.token_urlsafe(48))
print(f"TLS_CERT_FILE={root / 'cert.pem'}")
print(f"TLS_KEY_FILE={root / 'key.pem'}")
print("TLS_PORT=0")
if os.environ.get("AISIRKET_TARGET") == "oracle":
    print("ORACLE_APP_IMAGE=" + os.environ["ORACLE_APP_IMAGE"])
PY
if [[ ${AISIRKET_TARGET:-standard} == oracle ]]; then
    export AISIRKET_EVREN_ENV_FILE="$local_trial/evren.env"
    cp -- "$AISIRKET_ENV_FILE" "$local_trial/legacy.env"
    printf '%s\n' 'EVREN_ENABLED=false' 'EVREN_MODEL=legacy-fixture' 'PAID_API_ENABLED=true' >> "$local_trial/legacy.env"
    sudo python3 scripts/oracle-evren-config.py "$local_trial/legacy.env" "$AISIRKET_EVREN_ENV_FILE"
    test "$(stat -c '%u:%g:%a' "$local_trial/legacy.env")" = 0:0:600
    test "$(stat -c '%u:%g:%a' "$AISIRKET_EVREN_ENV_FILE")" = 0:1000:640
    sudo grep -qx 'EVREN_MODEL=legacy-fixture' "$AISIRKET_EVREN_ENV_FILE"
    sudo grep -qx 'PAID_API_ENABLED=false' "$AISIRKET_EVREN_ENV_FILE"
    sudo sh -c 'printf "%s\n" EVREN_MODEL=already-configured >> "$1"' _ "$AISIRKET_EVREN_ENV_FILE"
    before=$(sudo sha256sum "$AISIRKET_EVREN_ENV_FILE")
    sudo python3 scripts/oracle-evren-config.py "$local_trial/legacy.env" "$AISIRKET_EVREN_ENV_FILE"
    test "$before" = "$(sudo sha256sum "$AISIRKET_EVREN_ENV_FILE")"
    if AISIRKET_EVREN_ENV_FILE="$AISIRKET_ENV_FILE" AISIRKET_EVREN_WORKER=1 "${stack[@]}" config --quiet; then
        echo "Üretim env dosyasının worker mount olarak reddedilmesi gerekli." >&2
        exit 1
    fi
fi
"${stack[@]}" config --quiet
if [[ ${AISIRKET_TARGET:-standard} == oracle ]]; then
    "${stack[@]}" up -d --no-build --wait --wait-timeout 90
else
    "${stack[@]}" up -d --build --wait --wait-timeout 90
fi
if [[ ${AISIRKET_TARGET:-standard} == oracle ]]; then
    "${stack[@]}" exec -T worker sh -ec 'test "$(id -g)" = 1000 && test -r /app/.env && test ! -w /app/.env && grep -qx EVREN_MODEL=already-configured /app/.env && ! grep -q "^BOSS_PASSWORD=" /app/.env'
    "${stack[@]}" exec -T web test ! -e /app/.env
fi
export TEST_HTTPS_URL="https://localhost:$("${stack[@]}" port proxy 443 | awk -F: '{print $NF}')"
curl -fsS --retry 5 --retry-connrefused --cacert "$local_trial/cert.pem" "$TEST_HTTPS_URL/health"
.venv/bin/python - <<'PY'
import os
import ssl
import subprocess
import time
from pathlib import Path

import httpx

root = Path(os.environ["TRIAL_DIR"])
settings = dict(line.split("=", 1) for line in (root / "production.env").read_text().splitlines())
context = ssl.create_default_context(cafile=str(root / "cert.pem"))
compose = ["bash", "scripts/server-compose.sh"]
worker = subprocess.check_output([*compose, "ps", "-q", "worker"], text=True).strip()


def restarts():
    return int(subprocess.check_output(["docker", "inspect", worker, "--format", "{{.RestartCount}}"], text=True))


with httpx.Client(base_url=os.environ["TEST_HTTPS_URL"], verify=context, trust_env=False) as client:
    login = client.post("/api/session", json={"username": "patron", "password": settings["BOSS_PASSWORD"]})
    assert login.status_code == 204 and "Secure" in login.headers["set-cookie"]
    assert len(client.get("/api/organization").raise_for_status().json()["employees"]) == 25
    client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
    goal = client.post("/api/goals", json={"instruction": "[YEREL TEST] Kalıcı görev"}).raise_for_status().json()["id"]

    def tasks():
        record = next(row for row in client.get("/api/goals").raise_for_status().json() if row["id"] == goal)
        return [task["status"] for task in record["tasks"]]

    assert tasks() == ["queued", "queued"]
    # Let Docker observe a stable worker before simulating a process crash.
    time.sleep(10)
    before = restarts()
    child = r"""
import os, signal
from pathlib import Path
for process in Path('/proc').iterdir():
    if process.name.isdigit():
        try:
            command = (process / 'cmdline').read_bytes().split(b'\0')
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if command[1:] == [b'-m', b'backend.worker', b'']:
            os.kill(int(process.name), signal.SIGTERM)
            break
else:
    raise SystemExit('Worker süreci bulunamadı')
"""
    subprocess.run([*compose, "exec", "-T", "worker", "python", "-c", child], check=True)
    for _ in range(40):
        if restarts() > before:
            break
        time.sleep(.5)
    else:
        raise AssertionError("Worker otomatik olarak yeniden başlamadı")
    assert tasks() == ["queued", "queued"]
    client.put("/api/operations/stop", json={"stopped": False}).raise_for_status()
    for _ in range(40):
        if tasks() == ["done", "done"]:
            break
        time.sleep(.5)
    else:
        raise AssertionError("Yeniden başlayan worker kalıcı işi işlemedi")
    instruction = "[YEREL TEST] Zamanlayıcı"
    client.put("/api/operations/schedule", json={
        "instruction": instruction, "interval_seconds": 60,
    }).raise_for_status()
    subprocess.run([
        *compose, "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-U", "aisirket",
        "-d", "aisirket", "-c", "UPDATE operations SET due_at = now() - interval '1 second'",
    ], check=True)
    for _ in range(40):
        scheduled = [row for row in client.get("/api/goals").raise_for_status().json()
                     if row["instruction"] == instruction]
        if len(scheduled) == 1 and all(task["status"] == "done" for task in scheduled[0]["tasks"]):
            break
        time.sleep(.5)
    else:
        raise AssertionError("Zamanlanan görev bir kez oluşup tamamlanmadı")
    client.delete("/api/operations/schedule").raise_for_status()
print("HTTPS, Secure çerez, acil durdurma, kalıcı kuyruk, scheduler ve otomatik worker restart geçti.")
PY
bash scripts/backup.sh "$local_trial/db.dump"
restored=$(bash scripts/restore-check.sh "$local_trial/db.dump")
test "$restored" = 25
echo "PostgreSQL yedek geri yükleme geçti."
if [[ ${AISIRKET_TARGET:-standard} == oracle ]]; then
    unset ORACLE_APP_IMAGE
    good=$("${stack[@]}" exec -T web printenv AISIRKET_DATABASE_NAME)
    original=$(docker inspect "$("${stack[@]}" ps -q web)" --format '{{.Config.Image}}')
    broken="aisirket-web:oracle-$(printf 'f%.0s' {1..40})"
    next="aisirket-web:oracle-$(printf 'e%.0s' {1..40})"
    docker build --tag "$broken" - <<DOCKERFILE
FROM $original
ENTRYPOINT ["false"]
DOCKERFILE
    if AISIRKET_ROLLOUT_TIMEOUT=12 bash scripts/oracle-rollout.sh "$broken"; then
        echo "Bozuk imaj başarıyla etkinleşmemeliydi." >&2
        exit 1
    fi
    test "$("${stack[@]}" exec -T web printenv AISIRKET_DATABASE_NAME)" = "$good"
    test "$(docker inspect "$("${stack[@]}" ps -q web)" --format '{{.Config.Image}}')" = "$original"
    docker tag "$original" "$next"
    bash scripts/oracle-rollout.sh "$next"
    test "$("${stack[@]}" exec -T web printenv AISIRKET_DATABASE_NAME)" != "$good"
    test "$("${stack[@]}" exec -T db psql -X -At -U aisirket -d "$good" -c 'select count(*) from goals')" = 2
    restored_database=$("${stack[@]}" exec -T web printenv AISIRKET_DATABASE_NAME)
    test "$("${stack[@]}" exec -T db psql -X -At -U aisirket -d "$restored_database" -c 'select count(*) from goals')" = 2
    test "$before" = "$(sudo sha256sum "$AISIRKET_EVREN_ENV_FILE")"
    "${stack[@]}" exec -T worker test -r /app/.env
    echo "Bozuk sürümde otomatik geri dönüş, kalıcı veri ve EVREN izinleri doğrulandı."
fi
