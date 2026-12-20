#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay-evidence.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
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
    node "$e/verify_source_fields.cjs" "$r" orig >"$tmp/original.json"
node "$s/EXP1604/read_rf.cjs" "$r" "$n" "$tmp/excluded.json" |
    node "$e/verify_source_fields.cjs" "$r" net >"$tmp/net.json"
python3 -B "$e/propose.py" "$tmp/original.json" "$tmp/net.json" "$s/EXP1667" "$s/EXP1641" "$tmp/delta.json"
cmp "$tmp/delta.json" <(xz -dc "$e/delta.json.xz")
