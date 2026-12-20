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
python3 -B "$here/scope.py" "$s/EXP1635" >"$tmp/current-scope.json"
xz -dc "$s/EXP1586/scope.json.xz" >"$tmp/original-scope.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
node "$s/EXP1586/read_original.cjs" "$r" "$o" "$tmp/original-scope.json" |
    python3 -B "$here/read_footer.py" "$s" "$tmp/original-scope.json" >"$tmp/footer-original.json"
node "$s/EXP1586/read_net.cjs" "$r" "$n" "$tmp/originals.json" |
    python3 -B "$here/read_footer.py" "$s" net >"$tmp/footer-net.json"
node "$here/check_footer_native.cjs" "$r" "$s" "$o" "$tmp/footer-original.json" >"$tmp/native-original.json"
node "$here/check_footer_native.cjs" "$r" "$s" "$n" "$tmp/footer-net.json" >"$tmp/native-net.json"
python3 -B "$here/summarize.py" "$tmp/current-scope.json" "$tmp/native-original.json" "$tmp/native-net.json"
