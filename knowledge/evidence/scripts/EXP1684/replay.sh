#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1"); s=$(realpath "$2"); original=$(realpath "$3"); net=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/empty.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' > "$tmp/excluded.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$s/EXP1604/read_rf.cjs" "$reader" "$original" "$tmp/empty.json" |
    node "$here/check.cjs" "$reader" orig >"$tmp/original.json"
node "$s/EXP1604/read_rf.cjs" "$reader" "$net" "$tmp/excluded.json" |
    node "$here/check.cjs" "$reader" net >"$tmp/net.json"
python3 -B "$here/propose.py" "$s" "$tmp/original.json" "$tmp/net.json" "$tmp/delta.json" |
    cmp - <(xz -dc "$here/proof.json.xz")
cmp "$tmp/delta.json" <(xz -dc "$here/delta.json.xz")
