#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$d/read.cjs" "$p/EXP1522/census.cjs" > "$t/scopes.cjs"
node "$t/scopes.cjs" "$r" "$p" "$o" "$n" "$d/roster.json" | python3 -B "$d/report.py" "$p"
