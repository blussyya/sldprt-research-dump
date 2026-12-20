#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
xz -dc "$s/EXP1560/net-variants.json.xz" >"$tmp/previous.json"
node "$s/EXP1554/read_net.cjs" "$1" "$3" "$tmp/originals.json" |
 python3 -B "$here/replay.py" "$tmp/previous.json" |
 cmp - <(xz -dc "$here/net.json.xz")
