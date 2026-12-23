#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1")
d=$(cd "$(dirname "$0")" && pwd)
prev="$w/research/knowledge/evidence/scripts/EXP2491"
echo "4b28a58b663082e538f12b1be82419e96a2b1a14a0baba74502e64b11ec06852  $prev/proof.json" | sha256sum -c - >/dev/null
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cp -- "$prev/audit.inc" "$prev/inject.py" "$prev/replay.sh" "$t/"
python3 -B "$d/insert.py" "$prev/check.py" > "$t/check.py"
bash "$t/replay.sh" "$w" 2>"$t/cell" | cmp - "$prev/proof.json"
cmp "$t/cell" "$d/proof.json"
cat "$t/cell"
