#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [ "$#" -eq 2 ]; then
    pin=$(realpath "$2")
else
    pin="$t/knot-proof"
    xz -dc "$s/EXP2300/original.json.xz" >"$pin"
fi
python3 -B "$d/select.py" "$pin" >"$t/scope"
python3 -B "$d/make.py" "$s" "$d" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$d/cohort.json"
