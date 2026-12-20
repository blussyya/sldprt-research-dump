#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP746/original-related-fields.json.xz" >"$tmp/full-tables.json"
node "$here/read.cjs" "$1" "$s" "$3" "$tmp/full-tables.json" |
    python3 -B "$here/check_separator.py" | cmp - "$here/original-proof.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
for group in original net;do
 src=$3; skip="$tmp/none.json"; if [ "$group" = net ];then src=$4;skip="$tmp/originals.json";fi
 node "$s/EXP1620/read_rf.cjs" "$1" "$src" "$skip" |
    python3 -B "$here/scan_shape.py" >"$tmp/scan-$group.json"
 cmp "$tmp/scan-$group.json" <(xz -dc "$here/scan-$group.json.xz")
 node "$here/check_scope.cjs" "$1" "$s" "$src" "$tmp/scan-$group.json" >"$tmp/matched-$group.json"
 cmp "$tmp/matched-$group.json" <(xz -dc "$here/matched-$group.json.xz")
done
python3 -B "$here/propose.py" "$s/EXP1623" "$here/original-proof.json" "$tmp/matched-original.json" |
    cmp - <(xz -dc "$here/delta.json.xz")
