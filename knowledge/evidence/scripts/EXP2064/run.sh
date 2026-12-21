#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
{ cat "$p/EXP1460/native-input.cjs"
  printf '%s\n' "for(const h of proof.keys())if(!h.startsWith('0eab6495'))proof.delete(h);"
  sed '/if(!\/\\.sldprt\$\/i.test(name)/a\ if(!path.basename(name).startsWith("0eab6495"))continue;' "$p/EXP1552/read.cjs"
} | node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" <(xz -dc "$p/EXP1448/checked.json.xz") |
python3 -B "$d/check.py" "$p/EXP1552/check.py" "$p/EXP2026/inventory.json"
