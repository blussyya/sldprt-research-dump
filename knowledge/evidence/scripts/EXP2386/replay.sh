#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"; fi
python3 -B "$d/scope.py" "$s" "$rank" scope >"$t/scope"
if [[ $mode == original ]]; then f="$w/research"; else [[ $mode == net ]]; f="$w/net-source/parts"; fi
python3 -B "$s/EXP2262/read.py" "$s/EXP1990/read-rf.cjs" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
 python3 -B "$d/scope.py" "$s" "$rank" "$mode" >"$t/rows"
python3 -B "$s/EXP2215/make.py" "$s" | sed 's/||w.length!==5||/||w.length<5||/' >"$t/native.cjs"
cat "$d/native.inc" >>"$t/native.cjs"
node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/rows" >"$t/proof"
python3 -B - "$t/rows" "$t/proof" <<'PY'
import json,sys
scope,proof=map(lambda p:json.load(open(p)),sys.argv[1:])
print(json.dumps(dict(scope=scope['counts'],longRows=scope['longRows'],rows=proof),sort_keys=True,separators=(',',':')))
PY
