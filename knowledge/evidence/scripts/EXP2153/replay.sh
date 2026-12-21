#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp)
trap 'rm -f "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t" |
  python3 -B "$d/check.py" "$s"
