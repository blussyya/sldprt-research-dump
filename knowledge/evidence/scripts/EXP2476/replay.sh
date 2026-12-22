#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/scope"
python3 -B "$d/build.py" "$s/EXP1284/native_selection.cjs" "$d" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope" "$d/baseline.json"
