#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; rank=$(realpath "$3")
s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2264/audit.py" "$s" "$rank" | cmp - "$s/EXP2264/ledger.json"
python3 -B "$d/select.py" "$s" "$rank" scope >"$t/scope"
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
python3 -B "$s/EXP2262/read.py" "$s/EXP1990/read-rf.cjs" >"$t/rf.cjs"
node "$t/rf.cjs" "$r" "$f" "$t/scope" "$mode" | python3 -B "$d/select.py" "$s" "$rank" "$mode" >"$t/rows"
python3 -B "$d/build.py" "$s" "$d" >"$t/native.cjs"
node "$t/native.cjs" "$r" "$s" "$f" "$t/rows" >"$t/native"
python3 -B - "$mode" "$t/rows" "$t/native" <<'PY2'
import json,sys
m,a,b=sys.argv[1:]
x=json.load(open(a));n=json.load(open(b));assert len(x['rows'])==len(n)
print(json.dumps(dict(mode=m,counts=x['counts'],rows=n),sort_keys=True,separators=(',',':')))
PY2
