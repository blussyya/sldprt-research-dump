#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); mode=$2; d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" > "$rank"; fi
f="$w/research"
if [[ $mode == original ]]; then x=scope; else [[ $mode == net ]]; f="$w/net-source/parts"; x=net-scope; fi
python3 -B "$d/check.py" "$s" "$rank" "$x" > "$t/scope"
node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" |
    python3 -B "$d/check.py" "$s" "$rank" "$mode"
