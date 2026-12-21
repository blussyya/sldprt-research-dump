#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
prior="$p/EXP1848"
xz -dc "$p/EXP1839/final-proof.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$d/extend.py" "$prior/source.inc" "$d/precision.inc" > "$t/inc"
python3 -B "$prior/inject.py" "$p/EXP1843/read.cjs" "$t/inc" > "$t/read.cjs"
if ! node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" 2>"$t/geometry" |
    cmp - "$p/EXP1843/final-topology.json"; then tail -c 1700 "$t/geometry" >&2;exit 1;fi
python3 -B "$d/report.py" "$prior/proof.json.xz" < "$t/geometry"
