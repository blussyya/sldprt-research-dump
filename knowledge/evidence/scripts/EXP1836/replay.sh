#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
e="$p/EXP1833"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$p/EXP1809/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$e/extend.py" "$t/base" "$e/grid.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
python3 -B "$d/extend.py" "$e/check.py" "$d/curvature.inc" > "$t/report.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
    python3 -B "$t/report.py" "$p" "$e/proof.json" > "$t/proof"
sed -n '1p' "$t/proof" | cmp - "$e/proof.json"
sed -n '2p' "$t/proof"
