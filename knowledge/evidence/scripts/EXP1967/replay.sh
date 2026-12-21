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
  python3 -B "$d/contrast.py" "$t/read.cjs" > "$t/contrast.cjs"
  node "$t/contrast.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" > "$t/original.json"
  xz -dc "$d/original-contrast.json.xz" | cmp - "$t/original.json"
  python3 -B "$d/report.py" original "$d/original-contrast.json.xz" "$s" | cmp - "$d/original-summary.json"
  ;;
net)
  xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster.json"
  python3 -B "$d/make-net-tail.py" "$s/EXP1759/net-tail.inc" > "$t/net-tail.inc"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$d/inspect.inc" net "$t/net-tail.inc" > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/net-roster.json" > "$t/net.json" 2> "$t/net-counts.json"
  cmp "$d/net-counts.json" "$t/net-counts.json"
  xz -dc "$d/net.json.xz" | cmp - "$t/net.json"
  python3 -B "$d/report.py" net "$d/net.json.xz" "$s" | cmp - "$d/net-summary.json"
  ;;
*) exit 2 ;;
esac
