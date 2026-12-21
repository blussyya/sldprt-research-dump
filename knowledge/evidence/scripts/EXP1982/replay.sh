#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" > "$t/roster"
python3 -B "$d/inject.py" "$p" > "$t/check.cjs"
node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source/parts" "$t/roster" |
  python3 -B "$d/check.py" "$p/EXP1552/check.py" "$p/EXP1979/proof.json"
