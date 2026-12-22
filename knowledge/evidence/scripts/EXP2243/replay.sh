#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [ "$#" -ge 3 ]; then rank="$3"; else
 rank="$t/rank"; python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"
fi
python3 -B "$d/select.py" "$s" "$rank" scope > "$t/scope"
if [ "$mode" = original ]; then f="$w/research"; else f="$w/net-source/parts"; fi
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
 python3 -B "$d/select.py" "$s" "$rank" "$mode" |
 python3 -B "$d/sample.py" "$mode" > "$t/rows"
python3 -B "$s/EXP2215/make.py" "$s" | sed -e 's/||w.length!==5||/||w.length<5||/' >"$t/native.cjs"
cat "$d/native.inc" >>"$t/native.cjs"
node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/rows"
