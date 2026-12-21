#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames.json"
export CASES="$s/EXP2061/scope.json" FRAMES="$t/frames.json" TOPO="$s/EXP2065/roster.json" ROSTER="$s/EXP2065/roster.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$s/EXP2065/raw.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
 python3 -B "$d/check.py" "$s/EXP2049/check-cells.py" | cmp - "$d/proof.json"
