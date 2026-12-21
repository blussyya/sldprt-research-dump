#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$s" "$d/census.json" > "$t/scope"
python3 -B "$d/inject.py" "$s" "$d" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope"
