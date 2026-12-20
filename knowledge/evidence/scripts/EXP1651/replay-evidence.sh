#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay-evidence.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/empty.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
with lzma.open(sys.argv[1]) as source:
    print(json.dumps(sorted(json.load(source)),separators=(',',':')))
PY
node "$s/EXP1481/read_net.cjs" "$r" "$o" "$tmp/empty.json" |
    python3 -B "$here/find_lists.py" net >"$tmp/lists-original.json"
node "$s/EXP1481/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/find_lists.py" net >"$tmp/lists-net.json"
python3 -B "$here/find_lists.py" original "$s" "$o" "$tmp/lists-original.json" >"$tmp/lists-physical-map.json"
node "$here/check_body.cjs" "$r" "$s" "$o" "$tmp/lists-original.json" >"$tmp/bodies-original.json"
node "$here/check_body.cjs" "$r" "$s" "$n" "$tmp/lists-net.json" >"$tmp/bodies-net.json"
python3 -B "$here/make_evidence.py" "$s/EXP1645" "$s/EXP1641" "$tmp/lists-original.json" "$tmp/lists-net.json" \
    "$tmp/bodies-original.json" "$tmp/bodies-net.json" "$tmp/lists-physical-map.json"
