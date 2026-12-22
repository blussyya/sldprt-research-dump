#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=original
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2271/make.py" "$s" >"$t/read.cjs"
cat "$d/finish.inc" >>"$t/read.cjs"
if [ "$mode" = original ]; then f="$w/research"; else f="$w/net-source/parts"; fi
python3 -B - "$s/EXP2281/summary.json" "$d/prior.json" "$s/EXP2281/original.json.xz" "$d/frames.json" <<'PY2'
import json,lzma,sys
s,p,raw,manifest=sys.argv[1:5]
a=json.load(open(p)); r=json.load(open(s))
assert a==r['original']['planeChecks']
rows={x['h']:x for x in json.load(lzma.open(raw))}
m=json.load(open(manifest))
assert len(m)==6 and all(dict((k,rows[x['h']][k]) for k in x)==x for x in m)
PY2
python3 -B "$d/scope.py" "$s/EXP1448/checked.json.xz" "$d/prior.json" >"$t/scope"

node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" | python3 -B "$d/check.py" "$d/prior.json" "$d/frames.json"
