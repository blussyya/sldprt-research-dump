#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
xz -dc "$s/EXP1554/net.json.xz" >"$tmp/net.json"
xz -dc "$s/EXP1554/original.json.xz" >"$tmp/original.json"
node "$s/EXP1554/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/controls.py" "$s" "$tmp/net.json" net |
    python3 -B "$here/pack.py" net | cmp - <(xz -dc "$here/net-variants.json.xz")
node "$s/EXP1554/read_net.cjs" "$r" "$o" "$tmp/none.json" "$s/EXP1554/scope.json" |
    python3 -B "$here/controls.py" "$s" "$tmp/original.json" original |
    python3 -B "$here/pack.py" original | cmp - <(xz -dc "$here/original-controls-redacted.json.xz")
