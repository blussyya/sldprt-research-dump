#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
export SCOPE="$s/EXP2061/scope.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/scan.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster" >"$t/roster.json"
cmp "$t/roster.json" "$d/roster.json"
export CASES="$SCOPE" ROSTER="$t/roster.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/raw.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
 python3 -B "$d/check.py" "$s/EXP2049/check-cells.py" | cmp - "$d/proof.json"
