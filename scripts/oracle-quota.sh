#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 5 && $# != 6 ]]; then
    echo "Kullanım: bash scripts/oracle-quota.sh AY_GÜNÜ DİĞER_OCPU_SAAT DİĞER_GB_SAAT MEVCUT_DİSK_GB YENİ_BOOT_GB [RAM_GB]" >&2
    exit 2
fi
python3 - "$@" <<'PY'
from decimal import Decimal, InvalidOperation
import sys

try:
    days = int(sys.argv[1])
    cpu, memory, disk, boot = map(Decimal, sys.argv[2:6])
    vm_memory = int(sys.argv[6]) if len(sys.argv) > 6 else 10
except (ValueError, InvalidOperation):
    raise SystemExit("Kota değerleri sayı olmalı.")
if days not in range(28, 32) or vm_memory not in (10, 12) or not all(
    value.is_finite() and value >= 0 for value in (cpu, memory, disk, boot)
) or boot < 47:
    raise SystemExit("Ay 28–31 gün, RAM 10 veya 12 GB ve yeni boot diski en az 47 GB olmalı.")

cpu += 2 * days * 24
memory += vm_memory * days * 24
disk += boot
print(f"Aylık toplam: {cpu}/1500 OCPU-saat, {memory}/9000 GB-saat, {disk}/200 GB disk.")
if cpu > 1500 or memory > 9000 or disk > 200:
    raise SystemExit("Always Free hesabı sınırı aşıyor. Kaynak oluşturmayın.")
print("Girilen değerler sınır içinde. Console kota, bölge ve kapasite kontrolleri ayrıca gerekir.")
PY
