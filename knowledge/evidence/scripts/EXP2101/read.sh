#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
xz -dc "$s/EXP2029/residual.ndjson.xz" > "$t/residual"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/check.inc" original > "$t/read.cjs"
RESIDUAL="$t/residual" APPLIED="$s/EXP2084/delta.json" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames"
