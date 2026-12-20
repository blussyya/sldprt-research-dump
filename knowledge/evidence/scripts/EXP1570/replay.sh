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
xz -dc "$here/literal-scope.json.xz" >"$tmp/literal-scope.json"
xz -dc "$here/paired-scope.json.xz" >"$tmp/paired-scope.json"
python3 -B "$here/check_literal.py" "$s" original "$o" "$tmp/literal-scope.json" >"$tmp/original-literal.json"
node "$here/read_literal_net.cjs" "$r" "$n" "$tmp/originals.json" |
  python3 -B "$here/check_literal.py" "$s" net >"$tmp/net-literal.json"
node "$here/read_pairs.cjs" "$r" "$o" "$tmp/paired-scope.json" |
  python3 -B "$here/check_pairs.py" "$tmp/paired-scope.json" >"$tmp/original-pairs.json"
node "$here/read_pairs_net.cjs" "$r" "$n" "$tmp/originals.json" |
  python3 -B "$here/check_pairs.py" net >"$tmp/net-pairs.json"
python3 -B - "$tmp/net-pairs.json" >"$tmp/net-scope.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(json.dumps(dict(rows=[r for r in d['rows'] if int(r['h'][:2],16)<8 and r['c'] in (8000,11000,13000)]),sort_keys=True,separators=(',',':')))
PY
for g in original net; do
    dir=$o; pf="$tmp/original-pairs.json"
    if [ "$g" = net ]; then dir=$n; pf="$tmp/net-scope.json"; fi
    node "$here/check_native_boxes.cjs" "$r" "$s" "$dir" "$pf" >"$tmp/$g-native.json"
    for k in literal pairs native; do
        if [ "$g/$k" = net/pairs ]; then
            cmp "$tmp/$g-$k.json" <(cat "$here"/net-pairs.part??.xz | xz -dc)
        else
            cmp "$tmp/$g-$k.json" <(xz -dc "$here/$g-$k.json.xz")
        fi
    done
done
python3 -B "$here/propose.py" "$tmp/original-literal.json" "$tmp/original-pairs.json" "$tmp/original-native.json" >"$tmp/ranges.json"
cmp "$tmp/ranges.json" <(xz -dc "$here/proposed.json.xz")
python3 -B "$s/EXP1554/map.py" "$s/EXP1569/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1570 632
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
