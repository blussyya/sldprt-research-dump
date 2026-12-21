#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" > "$t/want"
python3 -B -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["scope"]))' < "$t/want" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
xz -dc "$p/EXP2029/residual.ndjson.xz" > "$t/residual"
python3 -B "$d/inject.py" "$p" "$d" > "$t/check.cjs"
WANTED="$t/want" RESIDUAL="$t/residual" node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames"
