#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"; mode="$2"
T=$(mktemp -d); trap 'rm -rf -- "$T"' EXIT
python3 -B "$D/links.py" "$S" > "$T/check.inc"
case "$mode" in
original)
   xz -dc "$S/EXP1670/scope.json.xz" > "$T/scope"
   xz -dc "$S/EXP1688/proof.json.xz" > "$T/frames"
   python3 -B "$S/EXP1753/inject.py" "$S/EXP1730/read.cjs" "$T/check.inc" original > "$T/read.cjs"
   export INTERSECTION_RESIDUAL="$T/ranges"
   xz -dc "$S/EXP1969/residual.ndjson.xz" > "$INTERSECTION_RESIDUAL"
   export INTERSECTION_RESIDUAL_SHA=00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
   node "$T/read.cjs" "$R" "$S" "$W/research" "$T/scope" "$T/frames";;
net)
   xz -dc "$S/EXP1448/checked.json.xz" > "$T/scope"
   python3 -B "$S/EXP1753/inject.py" "$S/EXP1744/read-net.cjs" "$T/check.inc" net "$S/EXP1782/net-tail.inc" > "$T/read.cjs"
   node "$T/read.cjs" "$R" "$S" "$W/net-source/parts" "$T/scope";;
*) exit 2;;
esac
