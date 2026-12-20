#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1"); s=$(realpath "$2"); original=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/scope.py" "$s/EXP1669" >"$tmp/gaps.json"
python3 -B - "$tmp/gaps.json" <<'PY' >"$tmp/input.json"
import json,sys
g=next(x for x in json.load(open(sys.argv[1])) if (x['pre'],x['post'])==('copiedNamingLink.savedSecond','parameterRelease.savedRelease'))
print(json.dumps(dict(rows=[[h,c,i,a,z] for h,i,c,a,z in g['rows']])))
PY
e="$s/EXP1570"
node "$e/read_pairs.cjs" "$reader" "$original" "$tmp/input.json" |
    python3 -B "$e/check_pairs.py" "$tmp/input.json" >"$tmp/pairs.json"
node "$e/check_native_boxes.cjs" "$reader" "$s" "$original" "$tmp/pairs.json" >"$tmp/native.json"
python3 -B "$here/propose_boxes.py" "$s" "$tmp/gaps.json" "$tmp/pairs.json" "$tmp/native.json"
