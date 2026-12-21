#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1839/final-proof.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$d/inject.py" "$p/EXP1843/read.cjs" "$d/source.inc" > "$t/read.cjs"
if ! node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" 2>"$t/geometry" | cmp - "$p/EXP1843/final-topology.json"; then tail -c 1400 "$t/geometry" >&2; exit 1; fi
cat "$t/geometry"
