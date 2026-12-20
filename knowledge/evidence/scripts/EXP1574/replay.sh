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
for k in body plane; do xz -dc "$here/$k-scope.json.xz" >"$tmp/$k-scope.json"; done
for g in original net; do
    target="$tmp/body-scope.json"; stem=rf-word-release; fixtures=$o
    if [ "$g" = net ]; then target=net; stem=rf-word-release-net; fixtures=$n; fi
    if [ "$g" = net ]; then
        node "$here/body_net_reader.cjs" "$r" "$n" "$tmp/originals.json"
    else
        node "$s/EXP1570/read_pairs.cjs" "$r" "$o" "$tmp/body-scope.json"
    fi | python3 -B "$here/body_layout.py" "$target" "$s" >"$tmp/$stem-layout.json"
    node "$here/body_native.cjs" "$r" "$s" "$fixtures" "$tmp/$stem-layout.json" >"$tmp/$stem-native.json"
    for k in layout native; do cmp "$tmp/$stem-$k.json" <(xz -dc "$here/$stem-$k.json.xz"); done
done
python3 -B "$here/body_join.py" "$s" "$tmp" >"$tmp/body-join.json"
node "$s/EXP1535/read_frames.cjs" "$r" "$o" "$tmp/none.json" "$tmp/plane-scope.json" >"$tmp/frames.ndjson"
python3 -B "$s/EXP1550/select.py" direct "$s" unused "$tmp/plane-scope.json" <"$tmp/frames.ndjson" >"$tmp/original-plane.json"
python3 -B "$here/compare_plane.py" "$s" "$tmp/plane-scope.json" "$tmp/original-plane.json" <"$tmp/frames.ndjson" >"$tmp/plane-copy.json"
node "$s/EXP1550/verify.cjs" "$r" "$s" "$o" "$tmp/original-plane.json" >"$tmp/native-plane.json"
node "$s/EXP1535/read_frames.cjs" "$r" "$n" "$tmp/originals.json" |
  python3 -B "$s/EXP1550/select.py" net "$s" unused >"$tmp/net-plane.json"
for k in body-join original-plane plane-copy native-plane net-plane; do cmp "$tmp/$k.json" <(xz -dc "$here/$k.json.xz"); done
python3 -B - "$tmp/body-join.json" "$tmp/plane-copy.json" >"$tmp/ranges.json" <<'PY'
import json,sys
body,planes=(json.load(open(p)) for p in sys.argv[1:])
rows=body['proposed']+[[r['file'],r['stream'],a,z,k]for r in planes for a,z,k in r['proposed']]
assert sum(z-a for _,_,a,z,_ in rows)==174
print(json.dumps(sorted(rows),separators=(',',':')))
PY
cmp "$tmp/ranges.json" <(xz -dc "$here/proposed.json.xz")
python3 -B "$s/EXP1554/map.py" "$s/EXP1570/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1574 174
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
