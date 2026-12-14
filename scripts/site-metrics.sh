#!/usr/bin/env bash
# Site dönüşüm özeti.
#
# Kullanım:
#   KEY=<METRICS_KEY> ./scripts/site-metrics.sh          # son 7 gün
#   KEY=<METRICS_KEY> ./scripts/site-metrics.sh 30       # son 30 gün
#
# Anahtar sunucuda /etc/butikai-public-site/release.env içindeki METRICS_KEY'dir.
set -euo pipefail

base=${BASE_URL:-https://butikai.online}
days=${1:-7}
: "${KEY:?METRICS_KEY gerekli: KEY=... $0}"

json=$(curl -fsS "$base/api/stats?key=$KEY&days=$days")

if command -v python3 >/dev/null 2>&1; then
  printf '%s' "$json" | python3 -m json.tool
elif command -v node >/dev/null 2>&1; then
  printf '%s' "$json" | node -e "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>console.log(JSON.stringify(JSON.parse(d),null,2)))"
else
  printf '%s\n' "$json"
fi
