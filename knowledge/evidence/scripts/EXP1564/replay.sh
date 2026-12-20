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
for g in original net; do
    dir=$o; [ "$g" = original ] || dir=$n
    node "$s/EXP1518/read.cjs" "$r" "$dir" |
      python3 -B "$here/scan.py" "$s" "$tmp/originals.json" "$g" >"$tmp/$g-graph.json"
    cmp "$tmp/$g-graph.json" <(xz -dc "$here/$g-graph.json.xz")
    node "$here/native.cjs" "$r" "$s" "$dir" "$tmp/$g-graph.json" >"$tmp/$g-native.json"
    cmp "$tmp/$g-native.json" <(xz -dc "$here/$g-native.json.xz")
done
python3 -B "$here/propose.py" "$s/EXP1557" "$tmp/original-graph.json" "$tmp/original-native.json" >"$tmp/propose.json"
cmp "$tmp/propose.json" <(xz -dc "$here/proposed.json.xz")
python3 -B -c "import json,sys; print(json.dumps(json.load(open(sys.argv[1]))['proposed'],separators=(',',':')))" "$tmp/propose.json" >"$tmp/ranges.json"
python3 -B "$s/EXP1557/map.py" "$s/EXP1557/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1564 1010
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
