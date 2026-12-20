#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
node "$s/EXP1554/read_net.cjs" "$r" "$o" "$tmp/none.json" "$here/scope.json" |
  python3 -B "$here/replay.py" "$s" "$here/scope.json" original >"$tmp/original.json"
cmp "$tmp/original.json" <(xz -dc "$here/original.json.xz")
node "$s/EXP1554/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
  python3 -B "$here/replay.py" "$s" "$here/scope.json" net |
  cmp - <(xz -dc "$here/net.json.xz")
python3 -B "$here/propose.py" "$tmp/original.json" "$here/scope.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" <(xz -dc "$here/proposed.json.xz")
python3 -B - "$tmp/proposed.json" <<'PY' >"$tmp/ranges.json"
from pathlib import Path
import json,sys
print(json.dumps([[h,i,a,b,k]for h,i,c,rs in json.loads(Path(sys.argv[1]).read_text()) for a,b,k in rs],separators=(',',':')))
PY
python3 -B "$s/EXP1554/map.py" "$s/EXP1564/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1569 2816
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
