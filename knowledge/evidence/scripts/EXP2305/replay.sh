#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; s="$w/research/knowledge/evidence/scripts"
base=${3:-"$s/EXP2300"}; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2271/make.py" "$s" >"$t/read.cjs"
python3 -B "$d/prepare.py" "$s" "$base" >>"$t/read.cjs"
python3 -B -c 'import json,lzma,sys;print(json.dumps(dict(rows=[q for q in json.load(lzma.open(sys.argv[1]))["rows"] if q["group"]==sys.argv[2] and q["sel"].get("selected") is not None])))' "$s/EXP1448/checked.json.xz" "$mode" >"$t/scope"
if [ "$mode" = net ]; then f="$w/net-source/parts"; else [[ $mode == original ]]; f="$w/research"; fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" |
  python3 -B "$d/check.py" "$s" "$mode" "$base"
