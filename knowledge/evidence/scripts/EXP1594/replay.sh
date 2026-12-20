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
    python3 -B "$here/plane_scope.py" original "$tmp/scope.json" >"$tmp/plane-original.json"
cmp "$tmp/plane-original.json" "$here/plane-original.json"
node "$here/native_planes.cjs" "$r" "$s" "$o" "$tmp/plane-original.json" >"$tmp/plane-native-original.json"
cmp "$tmp/plane-native-original.json" "$here/plane-native-original.json"
node "$here/read_rf.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/plane_scope.py" net "$tmp/scope.json" | cmp - "$here/plane-net.json"
python3 -B "$here/propose.py" "$tmp/plane-native-original.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/proposed.json"
python3 -B "$here/map_fields.py" "$s/EXP1593/counts.json" "$tmp/proposed.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1594 96
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
