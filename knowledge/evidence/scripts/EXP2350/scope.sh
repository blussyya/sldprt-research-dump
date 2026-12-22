#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/scope.py" "$s" "$mode" scope > "$t/scope"
f="$w/research"
if [[ $mode == net* ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" original |
 python3 -B "$d/scope.py" "$s" "$mode" check
