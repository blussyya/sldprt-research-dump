#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "${2:-$(dirname "$0")}");w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
node "$d/review.cjs" "$r" "$s" "$w/research" "$d/pairs.json" | cmp - "$d/incidence-proof.json"
node "$s/EXP1990/read-rf.cjs" "$r" "$w/research" "$d/pairs.json" > "$t/rf"
python -c 'import json,sys; print(json.dumps(dict(rows=[[h,i,c,a,z,"outside","bound",0]for h,i,c,cfg,a,z,d in json.load(open(sys.argv[1]))["rows"]])))' "$d/pairs.json" > "$t/scope"
python -B "$s/EXP1941/select.py" "$s" "$t/scope" original < "$t/rf" > "$t/anchors"
python -B "$d/registry.py" "$d/pairs.json" < "$t/rf" > "$t/raw"
python - "$t/raw" "$t/anchors" <<'PY' | cmp - "$d/registry-proof.json"
import collections,json,sys
a,b=(json.load(open(x))for x in sys.argv[1:])
anchors={(r[0],r[1]):r for r in b['anchors']}
assert len(anchors)==23 and not b['rows']
for h,i,c,at,start,cls,fr,doc,_ in a['rows']:
 q=anchors[h,i]; assert q[3]<at and (fr,doc)==(q[5],q[6]) and cls==fr+756
assert len(a['rows'])==26
print(json.dumps(dict(raw=a,allocationAnchors=b),separators=(',',':'),sort_keys=True))
PY
