#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/none.json"
xz -dc "$s/EXP186/atlas.json.xz" |
    python3 -B -c 'import json,sys; print(json.dumps(sorted(json.load(sys.stdin))))' >"$tmp/excluded.json"
python3 -B "$e/inject.py" "$s/EXP1674/check.cjs" >"$tmp/check.cjs"
node "$s/EXP1604/read_rf.cjs" "$r" "$o" "$tmp/none.json" |
    node "$tmp/check.cjs" "$r" orig >"$tmp/original.json"
node "$s/EXP1604/read_rf.cjs" "$r" "$n" "$tmp/excluded.json" |
    node "$tmp/check.cjs" "$r" net >"$tmp/net.json"
python3 -B "$e/propose.py" "$tmp/original.json" "$tmp/net.json" "$s/EXP1676" "$s/EXP1641" "$tmp/delta.json" |
    cmp - <(xz -dc "$e/proof.json.xz")
cmp "$tmp/delta.json" <(xz -dc "$e/delta.json.xz")
