#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2271/make.py" "$s" >"$t/read.cjs"
cat "$d/finish.inc" >>"$t/read.cjs"
if [ "$mode" = original ]; then f="$w/research"; else f="$w/net-source/parts"; fi
python3 -B -c 'import json,lzma,sys;print(json.dumps(dict(rows=[q for q in json.load(lzma.open(sys.argv[1]))["rows"] if q["group"]==sys.argv[2] and q["sel"].get("selected") is not None])))' "$s/EXP1448/checked.json.xz" "$mode" >"$t/scope"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope"
