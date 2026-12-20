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
for group in original net;do
 src=$3; skip="$tmp/none.json"; if [ "$group" = net ];then src=$4;skip="$tmp/originals.json";fi
 node "$s/EXP1620/read_rf.cjs" "$1" "$src" "$skip" |
    python3 -B "$here/read_edge_refs.py" >"$tmp/refs-$group.json"
 cmp "$tmp/refs-$group.json" "$here/refs-$group.json"
 node "$here/check_edge_refs.cjs" "$1" "$s" "$src" "$tmp/refs-$group.json" >"$tmp/exact-$group.json"
 cmp "$tmp/exact-$group.json" <(xz -dc "$here/exact-$group.json.xz")
done
python3 -B "$here/atlas_edge_ref.py" "$s" "$tmp/exact-original.json" >"$tmp/edges.json"
cmp "$tmp/edges.json" "$here/edge-atlas.json"
python3 -B "$here/propose.py" "$tmp/edges.json" | cmp - "$here/proposal.json"
