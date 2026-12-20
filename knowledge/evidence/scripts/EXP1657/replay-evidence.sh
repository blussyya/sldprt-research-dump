#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' >"$tmp/empty.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/excluded.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
python3 -B "$here/build_scope.py" "$s/EXP1655" >"$tmp/gaps.json"
node "$here/read_rf_keywords.cjs" "$r" "$o" "$tmp/empty.json" original |
    python3 -B "$here/select_zero.py" "$s" original "$tmp/gaps.json" >"$tmp/original.json"
node "$here/read_rf_keywords.cjs" "$r" "$n" "$tmp/excluded.json" net |
    python3 -B "$here/select_zero.py" "$s" net >"$tmp/net.json"
node "$here/check_zero_native.cjs" "$r" "$s" "$o" "$tmp/original.json" >"$tmp/native-original.json"
node "$here/check_zero_native.cjs" "$r" "$s" "$n" "$tmp/net.json" >"$tmp/native-net.json"
python3 -B "$here/summarize.py" "$tmp/original.json" "$tmp/native-original.json" "$tmp/net.json" "$tmp/native-net.json"
