#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
base=${2:-"$s/EXP2300"}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$base" >"$t/check.inc"
xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/baseline"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/check.inc" original >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/baseline" |
 python3 -B "$d/check.py" "$s" "$base"
