#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; p=$(realpath "$3")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
python3 -B "$d/scope.py" "$s" "$p" "$mode" > "$t/scope"
python3 -B "$d/make.py" "$s" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope"
