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
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/original-ids.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$s/EXP1518/read.cjs" "$r" "$o" |
 python3 -B "$here/candidates.py" "$s" >"$tmp/original.json"
node "$s/EXP1518/read.cjs" "$r" "$n" |
 python3 -B "$here/candidates.py" "$s" >"$tmp/net.json"
node "$s/EXP1518/read.cjs" "$r" "$n" |
 python3 -B "$here/net_classes.py" "$tmp/original-ids.json" | cmp - "$here/net-classes.json"
python3 -B "$here/split.py" "$tmp"
node "$here/native.cjs" "$r" "$s" "$o" "$tmp/candidate-0.json" >"$tmp/original-proof.json"
node "$here/native.cjs" "$r" "$s" "$n" "$tmp/candidate-1.json" >"$tmp/net-proof-1.json"
node "$here/native.cjs" "$r" "$s" "$n" "$tmp/candidate-2.json" >"$tmp/net-proof-2.json"
python3 -B "$here/audit.py" "$tmp" | cmp - "$here/proof.json"
node "$here/support.cjs" "$r" "$s" "$o" "$tmp/candidate-0.json" >"$tmp/support-0.json"
node "$here/support.cjs" "$r" "$s" "$n" "$tmp/candidate-1.json" >"$tmp/support-1.json"
node "$here/support.cjs" "$r" "$s" "$n" "$tmp/candidate-2.json" >"$tmp/support-2.json"
python3 -B - "$tmp" <<'JSON' | cmp - "$here/support.json"
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
data=[json.loads((p/f'support-{i}.json').read_text()) for i in (0,1,2)]
for q in data:
    for row in q['rows']:
        row[3]=[[x[0],x[1],*x[5]] for x in row[3] if x[5]]
print(json.dumps(data,separators=(',',':')))
JSON
