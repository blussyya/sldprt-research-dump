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
python3 -B "$here/census.py" "$s" | cmp - "$here/scope.json"
xz -dc "$here/original.json.xz" > "$tmp/original-proof.json"
python3 -B "$here/check.py" original "$s" "$o" "$here/scope.json" | cmp - "$tmp/original-proof.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
node "$here/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/check.py" net "$s" | cmp - <(xz -dc "$here/net.json.xz")
python3 -B "$here/propose.py" "$tmp/original-proof.json" "$here/scope.json" |
    cmp - <(xz -dc "$here/proposed.json.xz")
