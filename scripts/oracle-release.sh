#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 || $(uname -m) != aarch64 ]]; then
    echo "Kullanım: ARM64 Oracle sunucusunda bash scripts/oracle-release.sh ONAYLI_PAKET_DİZİNİ" >&2
    exit 2
fi
bundle=$(realpath "$1")
commit=$(<"$bundle/COMMIT")
test "$commit" = "${ORACLE_EXPECTED_COMMIT:-$(git rev-parse HEAD)}"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]]
image="aisirket-web:oracle-$commit"
if ! git diff --quiet HEAD --; then
    echo "Dağıtım checkout'unda yerel değişiklik var." >&2
    exit 2
fi
test "$(wc -l < "$bundle/COMMIT")" = 1
(
    cd "$bundle"
    sha256sum --check --strict SHA256SUMS
)
gh attestation verify "$bundle/image.tar.gz" --repo yunussvnc/aisirket \
    --signer-workflow yunussvnc/aisirket/.github/workflows/oracle.yml \
    --source-ref refs/heads/main --deny-self-hosted-runners
gzip -dc "$bundle/image.tar.gz" | docker load
test "$(docker image inspect "$image" --format '{{.Os}}/{{.Architecture}}')" = linux/arm64
test "$(docker image inspect "$image" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}')" = "$commit"
echo "Onaylı ARM64 imajı yüklendi. Üretim ortamındaki ORACLE_APP_IMAGE değeri şu imaj olmalı:"
printf '%s\n' "$image"
