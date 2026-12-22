#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/build.py" "$s/EXP1543/read.cjs" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$w/research" "$s/EXP1543/scope.json" | python3 -B "$d/check.py" "$s"
