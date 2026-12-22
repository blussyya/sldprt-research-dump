#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); edge=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP2271/original.json.xz" >"$t/original.json"
python3 -B "$s/EXP2273/select.py" "$t/original.json" >"$t/scope"
python3 -B "$d/select.py" "$s/EXP2277/preflight.json" "$edge" >"$t/target"
python3 -B "$s/EXP2277/augment.py" "$s/EXP2273/native.inc" "$t/target" >"$t/native.inc"
python3 -B "$s/EXP2273/make.py" "$s" "$t" >"$t/native.cjs"
python3 -B "$d/check-adapt.py" "$s/EXP2277/check.py" >"$t/check.py"
node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$t/check.py" "$s" "$t/target"
