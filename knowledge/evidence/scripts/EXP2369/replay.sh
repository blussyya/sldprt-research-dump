#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$d/rank.py" "$s" >"$rank"; fi
python3 -B "$d/check.py" "$s" "$rank" "$mode" scope > "$t/scope"
python3 -B "$d/make-reader.py" "$s" > "$t/read.cjs"
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$rank" "$mode" check
