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
node "$here/read_rf.cjs" "$r" "$o" "$tmp/none.json" "$here/scope.json" |
    python3 -B "$here/archived_pair.py" "$s" "$here/scope.json" original >"$tmp/original-layout.json"
cmp "$tmp/original-layout.json" "$here/original-layout.json"
node "$here/native_pair.cjs" "$r" "$s" "$o" "$tmp/original-layout.json" >"$tmp/native-original.json"
cmp "$tmp/native-original.json" "$here/native-original.json"
node "$here/read_rf.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/archived_pair.py" "$s" "$here/scope.json" net | cmp - "$here/net-layout.json"
python3 -B "$here/propose.py" "$tmp/native-original.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/proposed.json"
python3 -B "$here/map_fields.py" "$s/EXP1594/counts.json" "$tmp/proposed.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1598 816
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
