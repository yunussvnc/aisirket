#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -m) == aarch64 ]]
home_dir=${AISIRKET_UPDATE_DIR:-/var/lib/aisirket/updates}
umask 077
mkdir -p "$home_dir"
exec 9>"$home_dir/update.lock"
flock -n 9 || exit 0
export AISIRKET_TARGET=oracle
release_file=${AISIRKET_RELEASE_FILE:-/var/lib/aisirket/oracle-release.env}
if [[ -f "$release_file.previous" ]]; then
    cp -- "$release_file.previous" "$release_file"
    bash scripts/server-compose.sh up -d --no-build --wait --wait-timeout 90
    rm -f -- "$release_file.previous" "$release_file.activate"
    echo "Kesintiye uğrayan güncelleme geri alındı. Bu koşuda yeni sürüm başlatılmadı."
    exit 0
fi
if [[ -f "$release_file.activate" ]]; then
    bash scripts/server-compose.sh up -d --no-build --wait --wait-timeout 90
    rm -f -- "$release_file.activate"
    echo "Etkin imajın kesintiye uğrayan açılışı tamamlandı."
    exit 0
fi
repo=yunussvnc/aisirket
runs=$(gh run list --repo "$repo" --workflow oracle.yml --branch main --event workflow_dispatch \
    --status success --limit 20 --json databaseId,headSha --jq '.[] | [.databaseId,.headSha] | @tsv')
while IFS=$'\t' read -r id commit; do
    [[ "$id" =~ ^[0-9]+$ && "$commit" =~ ^[a-f0-9]{40}$ ]] || continue
    approval=$(gh run view "$id" --repo "$repo" --json jobs \
        --jq '[.jobs[] | select(.name == "approve-oracle" and .conclusion == "success")] | length')
    [[ "$approval" == 1 ]] || continue
    git fetch --no-tags https://github.com/yunussvnc/aisirket.git refs/heads/main
    git merge-base --is-ancestor "$commit" FETCH_HEAD
    container=$(bash scripts/server-compose.sh ps -q web)
    active_commit=$(docker inspect "$container" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}')
    [[ "$active_commit" =~ ^[a-f0-9]{40}$ ]]
    if [[ "$commit" == "$active_commit" ]]; then exit 0; fi
    git merge-base --is-ancestor "$active_commit" "$commit"
    if [[ -e "$home_dir/failed-$commit" ]]; then
        echo "Bu sürüm başarısız olarak kaydedildi; operatör incelemesi bekleniyor."
        exit 0
    fi
    bundle=$(mktemp -d "$home_dir/run-${id}.XXXXXX")
    gh run download "$id" --repo "$repo" --name oracle-arm64-approved --dir "$bundle"
    ORACLE_EXPECTED_COMMIT="$commit" bash scripts/oracle-release.sh "$bundle"
    if ! bash scripts/oracle-rollout.sh "aisirket-web:oracle-$commit"; then
        touch "$home_dir/failed-$commit"
        exit 1
    fi
    exit 0
done <<< "$runs"
