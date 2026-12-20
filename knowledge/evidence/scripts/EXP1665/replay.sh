#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' > "$tmp/none.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' > "$tmp/excluded.json"
import json,lzma,sys
with lzma.open(sys.argv[1]) as f:
    print(json.dumps(sorted(json.load(f)),separators=(',',':')))
PY
node "$s/EXP1604/read_rf.cjs" "$r" "$o" "$tmp/none.json" |
    node "$e/census.cjs" "$r" > "$tmp/census-orig.json"
node "$s/EXP1604/read_rf.cjs" "$r" "$n" "$tmp/excluded.json" |
    node "$e/census.cjs" "$r" > "$tmp/census-net.json"
cmp "$tmp/census-orig.json" "$e/census-orig.json"
cmp "$tmp/census-net.json" "$e/census-net.json"
node "$e/extract_bcurves.cjs" "$r" "$o" "$tmp/census-orig.json" |
    python3 -B "$e/prove_bcurves.py" "$s" | cmp - "$e/proof.json"
