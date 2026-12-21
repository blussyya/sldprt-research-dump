#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
python3 -B "$d/inject.py" "$s" >"$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$o" "$t/roster" "$n" | python3 -B "$d/cells.py" "${5:-$s/EXP1932/final.json}"
