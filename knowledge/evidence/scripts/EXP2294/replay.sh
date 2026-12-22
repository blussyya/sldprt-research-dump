#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [ "$#" -ge 3 ]; then rank="$3"; else
 rank="$t/rank"; python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"
fi
python3 -B "$d/check.py" "$s" scope "$rank" >"$t/scope"
if [ "$mode" = original ]; then f="$w/research"; else
 f="$w/net-source/parts"
 python3 -B -c 'import json,lzma,sys;print(json.dumps(dict(rows=[[h] for h in json.load(lzma.open(sys.argv[1]))])))' "$s/EXP186/atlas.json.xz" >"$t/scope"
fi
node "$s/EXP2013/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
 python3 -B "$d/check.py" "$s" "$mode" "$rank"
