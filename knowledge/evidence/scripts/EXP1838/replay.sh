#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
e="$p/EXP1833"; prior="$p/EXP1836"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
echo "a4dbc4086aeba4f2ecf2a84252a5388ed77b70ccf92e5e303612cf5d1cb7f8c7  $prior/result.json" | sha256sum -c --status
printf "%s\n" "9c355b853dc7c84ce9d8ad8be8f87a6af8ab745f51edf6408c9ec471fa12fcb3  $prior/extend.py" "eca6aa1c9ff6aafb754e4b711819f1bb5047128cf2a9f313dcfd80946fe83d23  $prior/curvature.inc" | sha256sum -c --status
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$p/EXP1809/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$e/extend.py" "$t/base" "$e/grid.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
python3 -B "$prior/extend.py" "$e/check.py" "$prior/curvature.inc" > "$t/curvature.py"
cat "$t/curvature.py" "$d/rounding.inc" > "$t/report.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
    python3 -B "$t/report.py" "$p" "$e/proof.json" > "$t/proof"
sed -n '1p' "$t/proof" | cmp - "$e/proof.json"
sed -n '2p' "$t/proof" | cmp - "$prior/result.json"
sed -n '3p' "$t/proof"
