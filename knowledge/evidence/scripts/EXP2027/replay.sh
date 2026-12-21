#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1977/residual.ndjson.xz" > "$t/residual"
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/read.cjs"
RESIDUAL="$t/residual" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames"
