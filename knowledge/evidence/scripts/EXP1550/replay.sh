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
python3 -B "$here/select.py" original "$s" "$o" "$here/scope.json" | cmp - "$here/layout.json"
node "$here/verify.cjs" "$r" "$s" "$o" "$here/layout.json" | cmp - "$here/proof.json"
printf '[]\n' >"$tmp/none.json"
node "$s/EXP1535/read_frames.cjs" "$r" "$o" "$tmp/none.json" "$here/scope.json" |
    python3 -B "$here/select.py" direct "$s" "$here/scope.json" | cmp - "$here/lw.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
node "$s/EXP1535/read_frames.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/select.py" net "$s" | cmp - "$here/net.json"
python3 -B "$here/propose.py" "$here/lw.json" "$here/scope.json" | cmp - "$here/proposed.json"
