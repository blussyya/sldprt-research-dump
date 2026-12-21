#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
node "$d/read.cjs" "$r" "$p" "$t/roster" "$o" "$n" | python3 -B "$d/census.py" "$p" > "$t/census.json"
cmp "$t/census.json" "$d/census.json"
python3 -B "$d/scope.py" < "$t/census.json" > "$t/selected"
node "$d/native.cjs" "$r" "$p" "$o" "$n" "$t/selected" > "$t/native.json"
cmp "$t/native.json" "$d/native.json"
python3 -B "$d/audit.py" "$t" | cmp - "$d/comparison.json"
cat "$d/comparison.json"
