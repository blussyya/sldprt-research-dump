#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); mode=$2; d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" > "$rank"; fi
python3 -B "$d/check.py" "$s" "$rank" scope > "$t/scope"
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
python3 -B "$s/EXP2262/read.py" "$s/EXP1990/read-rf.cjs" > "$t/rf.cjs"
sed -i "s/||(net||wanted.get(h).has(i))/||true/g; s/(net||wanted.get(h).has(i))&&x.name.endsWith/x.name.endsWith/g" "$t/rf.cjs"
node "$t/rf.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
    python3 -B "$d/check.py" "$s" "$rank" "$mode"
