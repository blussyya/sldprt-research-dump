#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"; fi
python3 -B "$s/EXP2264/audit.py" "$s" "$rank" | cmp - "$s/EXP2264/ledger.json"
python3 -B "$d/check.py" "$s" "$rank" scope >"$t/scope"
python3 -B "$d/reader.py" "$s/EXP1990/read-rf.cjs" >"$t/read.cjs"
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
 python3 -B "$d/check.py" "$s" "$rank" "$mode"
