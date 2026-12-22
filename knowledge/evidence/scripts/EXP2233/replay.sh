#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/checked"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$d/patch.py" "$s"; } > "$t/full"
for exp in 0 1; do
 EXP1945_ZERO_ONLY="$exp" node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/checked" < "$t/full" > "$t/$exp"
done
python3 -B "$d/check.py" "$s" "$t/0" "$t/1"
