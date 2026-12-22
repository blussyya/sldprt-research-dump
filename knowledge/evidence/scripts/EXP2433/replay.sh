#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [[ "$2" == net ]]; then
  node "$d/read-visual-net.cjs" "$w/reader-7fc7a2e" "$w/net-source/parts" | python3 -B "$d/check.py" "$s" net
else
  [[ "$2" == original ]]
  node "$s/EXP1543/read.cjs" "$w/reader-7fc7a2e" "$w/research" "$s/EXP1543/scope.json" | python3 -B "$d/check.py" "$s" original
fi
