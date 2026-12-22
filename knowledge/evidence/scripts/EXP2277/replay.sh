#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP2271/original.json.xz" >"$t/original.json"
python3 -B "$s/EXP2273/select.py" "$t/original.json" >"$t/scope"
python3 -B "$d/augment.py" "$s/EXP2273/native.inc" "$d/preflight.json" >"$t/native.inc"
python3 -B "$s/EXP2273/make.py" "$s" "$t" >"$t/native.cjs"
node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$d/preflight.json"
