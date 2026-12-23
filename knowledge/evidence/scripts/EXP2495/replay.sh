#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1")
d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"
prev="$s/EXP2491"
echo "4b28a58b663082e538f12b1be82419e96a2b1a14a0baba74502e64b11ec06852  $prev/proof.json" | sha256sum -c - >/dev/null
echo "b2192416e4f9b30a2b19b88430d53c573012da0bfc1b6bb53467ebca3db2b37e  $s/EXP2494/proof.json" | sha256sum -c - >/dev/null
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cp -- "$prev/inject.py" "$prev/replay.sh" "$t/"
python3 -B "$d/insert.py" audit "$prev/audit.inc" > "$t/audit.inc"
python3 -B "$d/insert.py" check "$prev/check.py" > "$t/check.py"
bash "$t/replay.sh" "$w" 2>"$t/gcd" | cmp - "$prev/proof.json"
cmp "$t/gcd" "$d/proof.json"
cat "$t/gcd"
