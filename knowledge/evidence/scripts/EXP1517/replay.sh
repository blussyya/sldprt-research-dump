#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
reader=$1
s=$2
original=$3
net=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/gaps.py" "$s" >"$tmp/gaps.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/original-ids.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$here/read.cjs" "$reader" "$original" original "$tmp/gaps.json" |
  python3 -B "$here/check.py" "$s" original "$tmp/gaps.json" | cmp - "$here/original.json"
node "$here/read.cjs" "$reader" "$net" net "$tmp/original-ids.json" |
  python3 -B "$here/check.py" "$s" net | cmp - "$here/net.json"
python3 -B "$here/propose.py" "$s" "$original" "$here/original.json" "$tmp/gaps.json" | cmp - "$here/proposed.json"
