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
xz -dc "$here/scope.json.xz" >"$tmp/scope.json"
node "$here/read_original.cjs" "$r" "$o" "$tmp/scope.json" |
    python3 -B "$here/read_words.py" "$s" "$tmp/scope.json" >"$tmp/config-property-name-layout.json"
node "$here/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/read_words.py" "$s" net >"$tmp/config-property-name-net-layout.json"
node "$here/native.cjs" "$r" "$s" "$o" "$tmp/config-property-name-layout.json" >"$tmp/config-property-name-native.json"
node "$here/native.cjs" "$r" "$s" "$n" "$tmp/config-property-name-net-layout.json" >"$tmp/config-property-name-net-native.json"
(cd "$tmp" && sha256sum -c "$here/intermediate.sha256")
python3 -B "$here/propose.py" "$tmp" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" <(xz -dc "$here/proposed.json.xz")
python3 -B -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["proposed"]))' "$tmp/proposed.json" >"$tmp/ranges.json"
python3 -B "$here/map_fields.py" "$s/EXP1585/counts.json" "$tmp/ranges.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1586 1048
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
python3 -B "$here/coverage.py" >"$tmp/full.json"
python3 -B - "$tmp/full.json" "$here/counts.json" <<'PY'
import json,sys
a,c=[json.load(open(p)) for p in sys.argv[1:]]
assert a['totals']['extractedOutside']==c['remainingBytes']['extracted']
assert a['totals']['extractedExplicitUnknown']==c['extractedExplicitUnknown']
PY
