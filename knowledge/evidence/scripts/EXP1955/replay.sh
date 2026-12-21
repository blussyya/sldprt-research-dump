#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
case "$2" in
original)
  xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" > "$t/proof.json"
  xz -dc "$d/original-proof.json.xz" | cmp - "$t/proof.json"
  python3 -B "$d/propose.py" "$t/proof.json" "$s/EXP1933/residual.ndjson.xz" "$s/EXP1853/delta.json" "$t/audit.json" | cmp - "$d/delta.json"
  cmp "$t/audit.json" "$d/audit.json"
  ;;
net)
  xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$d/inspect.inc" net "$d/net-tail.inc" > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/net-roster.json" > "$t/proof.json" 2> "$t/counts.json"
  cmp "$d/net-counts.json" "$t/counts.json"
  xz -dc "$d/net-proof.json.xz" | cmp - "$t/proof.json"
  ;;
*) exit 2 ;;
esac
