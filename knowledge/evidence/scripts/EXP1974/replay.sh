#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/extend.py" "$s" "$2" > "$t/inspect.inc"
case "$2" in
original)
  export RESIDUAL="$t/residual.ndjson" RESIDUAL_SHA=00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  xz -dc "$s/EXP1969/residual.ndjson.xz" > "$RESIDUAL"
  xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect.inc" original > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" > "$t/original.json"
  xz -dc "$d/original-proof.json.xz" | cmp - "$t/original.json"
  python3 -B "$d/propose.py" "$t/original.json" "$s" "$t/audit.json" | cmp - "$d/delta.json"
  cmp "$t/audit.json" "$d/audit.json"
  ;;
net)
  xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster.json"
  python3 -B "$d/make-net-tail.py" "$s/EXP1759/net-tail.inc" > "$t/net-tail.inc"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$t/net-tail.inc" > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/net-roster.json" > "$t/net.json" 2> "$t/net-counts.json"
  cmp "$d/net-counts.json" "$t/net-counts.json"
  xz -dc "$d/net-proof.json.xz" | cmp - "$t/net.json"
  ;;
*) exit 2 ;;
esac
