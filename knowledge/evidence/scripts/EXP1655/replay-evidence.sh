#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay-evidence.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '[]\n' > "$tmp/none.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' > "$tmp/excluded.json"
import json,lzma,sys
with lzma.open(sys.argv[1]) as f:
    print(json.dumps(sorted(json.load(f)),separators=(',',':')))
PY
python3 -B "$e/index.py" "$s/EXP1651" > "$tmp/gaps.json"
node "$s/EXP1604/read_rf.cjs" "$r" "$o" "$tmp/none.json" |
    python3 -B "$e/find_topology_backups.py" original "$tmp/gaps.json" > "$tmp/original.json"
node "$s/EXP1604/read_rf.cjs" "$r" "$n" "$tmp/excluded.json" |
    python3 -B "$e/find_topology_backups.py" net > "$tmp/net.json"
node "$e/check_body.cjs" "$r" "$s" "$o" "$tmp/original.json" > "$tmp/body-original.json"
node "$e/check_body.cjs" "$r" "$s" "$n" "$tmp/net.json" > "$tmp/body-net.json"
python3 -B "$e/prove.py" "$tmp/original.json" "$tmp/net.json" "$tmp/body-original.json" "$tmp/body-net.json"
