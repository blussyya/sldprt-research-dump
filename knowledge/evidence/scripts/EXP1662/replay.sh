#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1")
s=$(realpath "$2")
o=$(realpath "$3")
n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/empty.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/excluded.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
python3 -B "$s/EXP1655/index.py" "$s/EXP1655" >"$tmp/gaps.json"
node "$here/read_rf_keywords.cjs" "$r" "$o" "$tmp/empty.json" original |
    python3 -B "$here/redacted_census.py" "$s" original "$tmp/gaps.json"
node "$here/read_rf_keywords.cjs" "$r" "$n" "$tmp/excluded.json" net |
    python3 -B "$here/redacted_census.py" "$s" net
node "$here/native.cjs" "$r" "$s" "$o" "$here/native-in.json"
