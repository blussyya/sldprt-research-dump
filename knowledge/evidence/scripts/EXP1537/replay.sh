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
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
python3 -B - "$tmp/membership.json" <<'PY' >"$tmp/selected.json"
import json,sys
p=json.load(open(sys.argv[1]))
p['rows']=[r for r in p['rows'] if r['h'].startswith('86514282')]
assert len(p['rows'])==1 and p['rows'][0]['sel']['selected']==0
print(json.dumps(p,separators=(',',':')))
PY
node "$here/frames.cjs" "$r" "$s" "$o" "$n" "$tmp/membership.json" >"$tmp/framing.ndjson"
xz -dc "$here/framing.ndjson.xz" | cmp - "$tmp/framing.ndjson"
node "$here/read.cjs" "$r" "$s" "$o" "$n" "$tmp/selected.json" >"$tmp/native.ndjson"
for bits in 100 118; do
    python3 -B "$here/cert_parameters.py" "$s/EXP1485/verify.py" \
        "$s/EXP1534/tensor.py" "$tmp/native.ndjson" "$bits" >"$tmp/cert-$bits.json"
    cmp "$tmp/cert-$bits.json" "$here/cert-$bits.json"
done
python3 -B "$here/summarize.py" "$tmp/framing.ndjson" \
    "$tmp/cert-100.json" "$tmp/cert-118.json" | cmp - "$here/summary.json"
