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
for mode in original net; do
    root=$o; excl="$tmp/none.json"
    if [ "$mode" = net ]; then root=$n; excl="$tmp/excluded.json"; fi
    node "$s/EXP1481/read_net.cjs" "$r" "$root" "$excl" |
        python3 -B "$s/EXP1651/find_lists.py" net > "$tmp/lists-$mode.json"
    node "$s/EXP1604/read_rf.cjs" "$r" "$root" "$excl" |
        python3 -B "$e/check_relative_handles.py" "$tmp/lists-$mode.json" > "$tmp/relative-$mode.json"
done
python3 -B "$e/prove.py" "$tmp/relative-original.json" "$tmp/relative-net.json" "$s/EXP1651/proof.json.xz"
