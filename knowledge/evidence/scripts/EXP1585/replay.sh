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
xz -dc "$s/EXP1580/definition-scope.json.xz" >"$tmp/scope.json"
for g in original net; do
    dir=$o; ex="$tmp/none.json"
    if [ "$g" = net ]; then dir=$n; ex="$tmp/originals.json"; fi
    if [ "$g" = net ]; then
        cat "$here"/net.json.part??.xz | xz -dc >"$tmp/expected"
    else
        xz -dc "$here/original.json.xz" >"$tmp/expected"
    fi
    node "$s/EXP1580/read_config_definition.cjs" "$r" "$dir" "$ex" |
       python3 -B "$here/check.py" "$s" "$tmp/scope.json" "$g" |
       cmp - "$tmp/expected"
done
python3 -B - "$here/proposed.json" <<'PY' >"$tmp/ranges.json"
import json,sys
d=json.load(open(sys.argv[1]))
assert sum(z-a for h,i,c,rows in d for a,z,k in rows)==24
print(json.dumps([[h,i,a,z,k]for h,i,c,rows in d for a,z,k in rows],separators=(',',':')))
PY
python3 -B "$here/map_fields.py" "$s/EXP1580/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1585 24
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
