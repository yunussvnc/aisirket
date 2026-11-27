#!/usr/bin/env bash
set -euo pipefail

mode=${1:-check}
[[ "$mode" == check || "$mode" == install-check || "$mode" == install || "$mode" == upgrade ]]
. /etc/os-release
echo "Sunucu: $(hostname) · $PRETTY_NAME · $(uname -m)"
echo "CPU: $(nproc)"
free -h
df -h /
if [[ "$mode" == check ]]; then
    curl -fsS --max-time 10 -o /dev/null -w 'GitHub HTTPS: %{http_code}\n' https://github.com/
    exit 0
fi

commit=${2:-}
[[ "$commit" =~ ^[a-f0-9]{40}$ && ${3:-} == FREE_QUOTA_CHECKED ]]
if [[ $(uname -m) != aarch64 || "$ID" != ubuntu || "$VERSION_ID" != 24.04 ]] ||
   (( $(nproc) > 2 || $(awk '/^MemTotal:/ {print $2}' /proc/meminfo) > 12582912 )); then
    echo "Ubuntu 24.04 ARM64 ve en fazla 2 OCPU / 12 GB şartı sağlanmadı." >&2
    exit 1
fi
if [[ "$mode" == install-check ]]; then
    sudo -n true
    exit 0
fi
repo=/opt/ai-company-os
bundle="$HOME/.aisirket-release-$commit"
test -r "$bundle/image.tar.gz"
test "$(cat "$bundle/COMMIT")" = "$commit"
sudo -n true

if [[ "$mode" == upgrade ]]; then
    test -d "$repo/.git"
    sudo -n test -f /etc/aisirket/production.env
else
    sudo apt-get update
    sudo env DEBIAN_FRONTEND=noninteractive apt-get upgrade -y
    sudo apt-get install -y docker.io docker-compose-v2 git ca-certificates curl openssl
    sudo timedatectl set-timezone Europe/Istanbul
    sudo systemctl enable --now docker
fi
sudo docker compose version
if ! gh attestation verify --help >/dev/null 2>&1; then
    cli_key=$(mktemp)
    trap 'rm -f "$cli_key"' EXIT
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o "$cli_key"
    sudo install -m 0644 "$cli_key" /usr/share/keyrings/githubcli-archive-keyring.gpg
    printf '%s\n' 'deb [arch=arm64 signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main' |
        sudo tee /etc/apt/sources.list.d/github-cli.list >/dev/null
    sudo apt-get update
    sudo apt-get install -y gh
fi
gh attestation verify --help >/dev/null

if [[ ! -e "$repo" ]]; then
    sudo install -d -o "$(id -u)" -g "$(id -g)" -m 0750 "$repo"
    git -C "$repo" clone https://github.com/yunussvnc/aisirket.git .
fi
cd "$repo"
test "$(git remote get-url origin)" = https://github.com/yunussvnc/aisirket.git
test -z "$(git status --porcelain)"
git fetch --no-tags origin main
git merge-base --is-ancestor "$commit" FETCH_HEAD
git switch --detach "$commit"
(
    cd "$bundle"
    sha256sum --check --strict SHA256SUMS
)
gh attestation verify "$bundle/image.tar.gz" --repo yunussvnc/aisirket \
    --signer-workflow yunussvnc/aisirket/.github/workflows/oracle.yml \
    --source-ref refs/heads/main --deny-self-hosted-runners
gzip -dc "$bundle/image.tar.gz" | sudo docker load
image="aisirket-web:oracle-$commit"
test "$(sudo docker image inspect "$image" --format '{{.Os}}/{{.Architecture}}')" = linux/arm64
test "$(sudo docker image inspect "$image" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}')" = "$commit"

if [[ "$mode" == upgrade ]]; then
    sudo mkdir -p /var/lib/aisirket/updates
    sudo flock /var/lib/aisirket/updates/update.lock bash -euc '
        python3 scripts/oracle-evren-config.py /etc/aisirket/production.env /etc/aisirket/evren.env
        bash scripts/oracle-rollout.sh "$1"
    ' _ "$image"
    sudo env AISIRKET_TARGET=oracle bash scripts/server-compose.sh ps
    exit 0
fi

# First install only. Existing configuration and database volumes stay in place.
sudo install -d -m 0755 /etc/aisirket
sudo bash -se -- "$image" <<'ROOT_SETUP'
umask 077
if [[ -e /etc/aisirket/production.env ]]; then
    if grep -qxF "ORACLE_APP_IMAGE=$1" /etc/aisirket/production.env &&
       grep -qxF 'TLS_BIND=127.0.0.1' /etc/aisirket/production.env; then
        exit 0
    fi
    echo "Başka üretim ayarı var. Oracle güncelleme akışını kullanın." >&2
    exit 1
fi
if [[ ! -e /etc/aisirket/tunnel.pem && ! -e /etc/aisirket/tunnel.key ]]; then
    openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=localhost \
        -addext 'subjectAltName=DNS:localhost' -keyout /etc/aisirket/tunnel.key \
        -out /etc/aisirket/tunnel.pem 2>/dev/null
    chmod 644 /etc/aisirket/tunnel.pem
fi
test -s /etc/aisirket/tunnel.pem && test -s /etc/aisirket/tunnel.key
db=$(openssl rand -hex 24)
pw=$(openssl rand -hex 24)
session=$(openssl rand -hex 48)
set -o noclobber
cat > /etc/aisirket/production.env <<ENV
POSTGRES_PASSWORD=$db
DATABASE_URL=postgresql+psycopg://aisirket:$db@db/aisirket
BOSS_USERNAME=patron
BOSS_PASSWORD=$pw
SESSION_KEY=$session
ORACLE_APP_IMAGE=$1
TLS_BIND=127.0.0.1
TLS_PORT=8443
TLS_CERT_FILE=/etc/aisirket/tunnel.pem
TLS_KEY_FILE=/etc/aisirket/tunnel.key
SERPAPI_ENABLED=0
EVREN_ENABLED=false
PAID_API_ENABLED=false
ENV
ROOT_SETUP
sudo python3 scripts/oracle-evren-config.py /etc/aisirket/production.env /etc/aisirket/evren.env
sudo env AISIRKET_TARGET=oracle bash scripts/server-compose.sh config --quiet
sudo env AISIRKET_TARGET=oracle bash scripts/server-compose.sh up -d --no-build --wait --wait-timeout 120
sudo env AISIRKET_TARGET=oracle bash scripts/server-compose.sh ps
curl -fsS --cacert /etc/aisirket/tunnel.pem https://localhost:8443/health
echo "HTTPS hazır ve sunucu loopback arayüzünde dinliyor."
