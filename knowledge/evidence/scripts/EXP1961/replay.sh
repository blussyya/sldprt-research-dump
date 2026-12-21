#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/extend.py" "$s/EXP1889/inspect.inc" > "$t/inspect.inc"
case "$2" in
original)
  export RESIDUAL="$t/residual.ndjson" RESIDUAL_SHA=676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64
  xz -dc "$s/EXP1933/residual.ndjson.xz" > "$RESIDUAL"
  xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect.inc" original > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" > "$t/proof.json"
  xz -dc "$d/original-proof.json.xz" | cmp - "$t/proof.json"
  python3 -B "$d/propose.py" "$t/proof.json" "$s" "$t/audit.json" | cmp - "$d/delta.json"
  cmp "$t/audit.json" "$d/audit.json"
  ;;
net)
  xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster.json"
  python3 -B "$d/net-inject.py" "$t/inspect.inc" > "$t/net-inspect.inc"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/net-inspect.inc" net "$d/net-tail.inc" > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/net-roster.json" > "$t/proof.json" 2> "$t/counts.json"
  cmp "$d/net-counts.json" "$t/counts.json"
  xz -dc "$d/net-proof.json.xz" | cmp - "$t/proof.json"
  ;;
*) exit 2 ;;
esac
