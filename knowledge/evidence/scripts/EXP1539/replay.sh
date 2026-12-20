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
xz -dc "$here/scope.json.xz" >"$tmp/scope.json"
xz -dc "$here/net-layout.json.xz" >"$tmp/net-layout.json"
python3 -B "$here/census.py" "$s" | cmp - "$tmp/scope.json"
python3 -B "$here/select.py" original "$s" "$o" "$tmp/scope.json" | cmp - "$here/layout.json"
node "$here/verify.cjs" "$r" "$s" "$o" "$here/layout.json" | cmp - "$here/proof.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
node "$here/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/select.py" net "$s" | cmp - <(xz -dc "$here/net-layout.json.xz")
node "$here/verify.cjs" "$r" "$s" "$n" "$tmp/net-layout.json" | cmp - <(xz -dc "$here/net-proof.json.xz")
python3 -B "$here/propose.py" "$here/proof.json" "$tmp/scope.json" | cmp - "$here/proposed.json"
