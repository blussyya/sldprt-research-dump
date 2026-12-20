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
python3 -B "$here/check.py" original "$s" "$o" "$here/scope.json" | cmp - "$here/layout.json"
node "$here/native.cjs" "$r" "$s" "$o" | cmp - "$here/native.json"
python3 -B "$here/summarize.py" "$here/layout.json" "$here/native.json" | cmp - "$here/checks.json"
node "$here/archive_stop.cjs" "$r" "$s" "$o" "$here/layout.json" | cmp - "$here/archive-stop.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/original.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$here/read_net.cjs" "$r" "$n" "$tmp/original.json" |
  python3 -B "$here/check.py" net "$s" | cmp - "$here/net.json"
