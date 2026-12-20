#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
node "$here/read_rf.cjs" "$1" "$3" "$tmp/none.json" |
    python3 -B "$here/read_loop.py" >"$tmp/original.json"
cmp "$tmp/original.json" "$here/loop-all-original.json"
node "$here/read_rf.cjs" "$1" "$4" "$tmp/originals.json" |
    python3 -B "$here/read_loop.py" | cmp - "$here/loop-net.json"
node "$here/check_native_loop.cjs" "$1" "$s" "$3" "$tmp/original.json" >"$tmp/native.json"
cmp "$tmp/native.json" <(xz -dc "$here/loop-native.json.xz")
python3 -B "$here/atlas_overlap.py" "$s" "$tmp/original.json" >"$tmp/overlap.json"
cmp "$tmp/overlap.json" "$here/atlas-overlap.json"
python3 -B "$here/propose_loop_names.py" "$tmp/native.json" "$tmp/overlap.json" >"$tmp/proposal.json"
cmp "$tmp/proposal.json" "$here/loop-proposal.json"
python3 -B "$here/map_loop_names.py" "$s/EXP1614/counts.json" "$tmp/proposal.json" "$tmp/delta.json.xz" "$tmp/counts.json"
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
