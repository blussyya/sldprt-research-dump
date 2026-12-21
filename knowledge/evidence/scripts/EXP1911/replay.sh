#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");a=$(realpath "$3");b=$(realpath "$4")
x=$(realpath "$5");y=$(realpath "$6");z=$(realpath "$7")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
python3 -B "$d/inject.py" "$s" "$x" "$y" "$z" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$a" "$b" "$t/roster" |
 python3 -B "$d/check.py" "$s/EXP1894/final.json" "$x/final.json" "$y/final.json" "$z/final.json"
