#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames.json"
export CELLS="$s/EXP2049/physical-proof.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/select.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" >"$t/topology.json"
cmp "$t/topology.json" "$d/topology.json"
export CASES="$s/EXP2049/census.json" FRAMES="$t/frames.json" TOPO="$t/topology.json"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/physical.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" |
 python3 -B "$d/check.py" "$s/EXP2049/check-cells.py" | cmp - "$d/proof.json"
