#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/scope"
{ python3 -B "$p/EXP1875/make.py" "$p" "$p/EXP1843" | sed '/^const reports=\[\];/,$d'
  sed '/^ function layout(/,$d' "$p/EXP1979/whole.inc"
  python3 -B "$d/inject.py" "$d/../EXP2054/check.inc"
} > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" | python3 -B "$d/check.py" "$p/EXP1982/check.py" "$d/../EXP2054/proof.json"
