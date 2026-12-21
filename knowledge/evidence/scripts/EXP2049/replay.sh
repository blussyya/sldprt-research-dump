#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/census.inc" "$d/control.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" >"$t/census.json"
cmp "$t/census.json" "$d/census.json"
export CASES="$t/census.json" FRAMES="$t/frames.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/physical.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" |
 python3 -B "$d/check-cells.py" | cmp - "$d/physical-proof.json"
