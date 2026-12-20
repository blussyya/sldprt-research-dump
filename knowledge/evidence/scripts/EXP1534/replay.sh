#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
 echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
 exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP1448/checked.json.xz" <<'PY' >"$tmp/membership.json"
import json,lzma,sys
p=json.load(lzma.open(sys.argv[1]))
p['rows']=[r for r in p['rows'] if r['h'].startswith('86514282')]
assert len(p['rows'])==1 and p['rows'][0]['sel']['selected']==0
print(json.dumps(p,separators=(',',':')))
PY
node "$here/read.cjs" "$r" "$s" "$o" "$n" "$tmp/membership.json" >"$tmp/native.ndjson"
for depth in 64 96; do
 python3 -B "$here/piecewise.py" "$s/EXP1485/verify.py" "$tmp/native.ndjson" "$depth" >"$tmp/proof-$depth.json"
 xz -dc "$here/proof-$depth.json.xz" | cmp - "$tmp/proof-$depth.json"
done
python3 -B "$here/adjacency.py" "$tmp/native.ndjson" >"$tmp/adjacency.json"
cmp "$tmp/adjacency.json" "$here/adjacency.json"
python3 -B "$here/audit.py" "$tmp" | cmp - "$here/summary.json"
python3 -B "$here/control.py" "$tmp/native.ndjson" >"$tmp/old-check-input.ndjson"
for n in check check_multi; do
    sed 's/assert len(rows)==53/assert len(rows)==7/' "$s/EXP1513/$n.py" >"$tmp/$n.py"
    python3 -B "$tmp/$n.py" "$s/EXP1485/verify.py" "$tmp/old-check-input.ndjson" | cmp - "$here/$n.json"
done
