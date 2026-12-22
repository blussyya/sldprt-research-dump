#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${2:-"$t/rank"}; parent=${3:-"$s/EXP2354"}
if [[ $# == 1 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" > "$rank"; fi
python3 -B "$d/build.py" "$parent" > "$t/check.py"
python3 -B "$t/check.py" "$s" "$rank" scope > "$t/scope"
python3 -B "$s/EXP2262/read.py" "$s/EXP1990/read-rf.cjs" > "$t/rf.cjs"
node "$t/rf.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope" original |
    python3 -B "$t/check.py" "$s" "$rank" original "$parent"
