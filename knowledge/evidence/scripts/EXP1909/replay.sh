#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); a=$(realpath "$3"); b=$(realpath "$4"); h=$(realpath "$5"); g=$(realpath "$6")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
python3 -B "$d/inject.py" "$s" "$h" "$g" >"$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$a" "$b" "$t/roster" | python3 -B "$d/compare.py" "$s/EXP1894/final.json" "$h/final.json" "$g/final.json"
