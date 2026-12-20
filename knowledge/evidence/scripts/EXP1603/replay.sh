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
xz -dc "$here/scope.json.xz" >"$tmp/scope.json"
node "$here/read_rf.cjs" "$r" "$o" "$tmp/none.json" "$tmp/scope.json" |
    python3 -B "$here/pair_layout.py" "$s" "$tmp/scope.json" original >"$tmp/original-layout.json"
cmp "$tmp/original-layout.json" <(xz -dc "$here/original-layout.json.xz")
node "$here/pair_native.cjs" "$r" "$s" "$o" "$tmp/original-layout.json" >"$tmp/native-original.json"
cmp "$tmp/native-original.json" <(xz -dc "$here/native-original.json.xz")
node "$here/read_rf.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/pair_layout.py" "$s" "$tmp/scope.json" net | cmp - "$here/net-layout.json"
python3 -B "$here/propose.py" "$tmp/scope.json" "$tmp/native-original.json" "$tmp/sibling-controls.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/proposed.json"
cmp "$tmp/sibling-controls.json" "$here/sibling-controls.json"
python3 -B "$here/flatten.py" "$tmp/scope.json" "$tmp/proposed.json" >"$tmp/flat.json"
cmp "$tmp/flat.json" "$here/flat.json"
python3 -B "$here/map_fields.py" "$s/EXP1599/counts.json" "$tmp/flat.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1603 1088
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
