#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1")
s=$(realpath "$2")
original=$(realpath "$3")
net=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/excluded.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
python3 -B "$s/EXP1655/index.py" "$s/EXP1641" >"$tmp/gaps.json"
python3 -B "$here/scope.py" "$s" "$tmp/gaps.json" >"$tmp/scope.json"
node "$here/probe.cjs" "$reader" "$s" "$original" "$tmp/scope.json" >"$tmp/original.json"
node "$s/EXP1604/read_rf.cjs" "$reader" "$net" "$tmp/excluded.json" |
    python3 -B "$here/net_scope.py" "$s" >"$tmp/net.json"
python3 -B "$here/propose.py" "$tmp/original.json" "$tmp/net.json" "$tmp/gaps.json" >"$tmp/proposed.json"
cat "$tmp/original.json" "$tmp/net.json" "$tmp/proposed.json"
