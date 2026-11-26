#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 || ! "$1" =~ ^aisirket-web:oracle-[a-f0-9]{40}$ ]]; then
    echo "Kullanım: bash scripts/oracle-rollout.sh ONAYLI_YEREL_İMAJ" >&2
    exit 2
fi
export AISIRKET_TARGET=oracle
release_file=${AISIRKET_RELEASE_FILE:-/var/lib/aisirket/oracle-release.env}
recovery_file="${release_file}.previous"
activation_file="${release_file}.activate"
candidate_image=$1
stack=(bash scripts/server-compose.sh)
container=$("${stack[@]}" ps -q web)
previous_image=$(docker inspect "$container" --format '{{.Config.Image}}')
previous_db=$("${stack[@]}" exec -T web printenv AISIRKET_DATABASE_NAME)
[[ "$previous_db" =~ ^[a-z0-9_]+$ ]]
[[ "$previous_image" =~ ^aisirket-web:oracle-[a-f0-9]{40}$ ]]
if [[ "$previous_image" == "$candidate_image" ]]; then
    exit 0
fi
candidate_commit=${candidate_image#aisirket-web:oracle-}
database="aisirket_r_${candidate_commit:0:12}_$(date +%s)"
[[ "$database" =~ ^[a-z0-9_]+$ ]]
pin() {
    local image=$1 db=$2 proposed
    proposed=$(mktemp "${release_file}.XXXXXX")
    chmod 600 "$proposed"
    printf 'ORACLE_APP_IMAGE=%s\nORACLE_DATABASE_NAME=%s\n' "$image" "$db" > "$proposed"
    mv -f -- "$proposed" "$release_file"
}
size=$("${stack[@]}" exec -T db psql -X -At -U aisirket -d postgres -c "SELECT pg_database_size('$previous_db')")
free_kb=$("${stack[@]}" exec -T db df -Pk /var/lib/postgresql/data | awk 'END {print $4}')
[[ "$size" =~ ^[0-9]+$ && "$free_kb" =~ ^[0-9]+$ ]]
if (( free_kb * 1024 < size * 3 + 1073741824 )); then
    echo "Güvenli veritabanı kopyası için yeterli disk alanı yok." >&2
    exit 1
fi
rollback() {
    local outcome=$?
    trap - EXIT
    if (( outcome != 0 )); then
        echo "Yeni sürüm hazır olmadı. Önceki imaj ve veritabanına dönülüyor." >&2
        pin "$previous_image" "$previous_db"
        if "${stack[@]}" up -d --no-build --wait --wait-timeout 90; then
            rm -f -- "$recovery_file" "$activation_file"
        else
            echo "Önceki sürüm geri başlatılamadı." >&2
        fi
    fi
    exit "$outcome"
}
pin "$previous_image" "$previous_db"
cp -- "$release_file" "$recovery_file"
unset ORACLE_APP_IMAGE ORACLE_DATABASE_NAME
trap rollback EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
"${stack[@]}" stop proxy worker web
"${stack[@]}" exec -T db createdb -U aisirket "$database"
"${stack[@]}" exec -T db pg_dump -U aisirket -Fc "$previous_db" |
    "${stack[@]}" exec -T db pg_restore -U aisirket --exit-on-error -d "$database"

# Candidate web runs migrations and readiness checks on the isolated database.
ORACLE_APP_IMAGE="$candidate_image" ORACLE_DATABASE_NAME="$database" \
    "${stack[@]}" up -d --no-build --wait --wait-timeout "${AISIRKET_ROLLOUT_TIMEOUT:-90}" web
pin "$candidate_image" "$database"
"${stack[@]}" up -d --no-build --wait --wait-timeout 90 worker
# Persist the cutover before opening traffic. A crash after this point must
# start the selected candidate, since it may already have accepted writes.
touch "$activation_file"
rm -f -- "$recovery_file"
trap - EXIT
"${stack[@]}" up -d --no-build --wait --wait-timeout 90 proxy
rm -f -- "$activation_file"
echo "Yeni sürüm etkin; önceki imaj ve veritabanı saklandı."
