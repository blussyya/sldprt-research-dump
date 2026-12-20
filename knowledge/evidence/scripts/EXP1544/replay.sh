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
python3 -B - "$s/EXP1448/checked.json.xz" <<'PY' >"$tmp/selected.json"
import json,lzma,sys
p=json.load(lzma.open(sys.argv[1]))
p['rows']=[r for r in p['rows'] if r['h'].startswith('86514282')]
assert len(p['rows'])==1 and p['rows'][0]['sel']['selected']==0
print(json.dumps(p,separators=(',',':')))
PY
node "$s/EXP1537/read.cjs" "$r" "$s" "$o" "$n" "$tmp/selected.json" > "$tmp/native.ndjson"
xz -dc "$s/EXP1534/proof-96.json.xz" > "$tmp/branch.json"
for nbits in 64 96; do
    python3 -B "$here/check.py" "$s/EXP1485/verify.py" "$s" "$tmp/native.ndjson" "$tmp/branch.json" "$nbits" |
        cmp - "$here/checked-$nbits.json"
done
python3 -B "$here/summary.py" "$here/checked-64.json" "$here/checked-96.json" |
    cmp - "$here/summary.json"
