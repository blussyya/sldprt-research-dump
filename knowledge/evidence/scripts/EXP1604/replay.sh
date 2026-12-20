#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/originals.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1]))),separators=(',',':')))
PY
printf '[]\n' >"$tmp/none.json"
python3 -B "$here/scope.py" "$s/EXP1603" >"$tmp/scope.json"
for g in original net; do
    dir=$o; ex="$tmp/none.json"
    if [ "$g" = net ]; then dir=$n;ex="$tmp/originals.json";fi
    node "$here/read_rf.cjs" "$r" "$dir" "$ex" |
        python3 -B "$here/derive.py" "$g" "$tmp/scope.json" >"$tmp/layout.ndjson"
    node "$here/native.cjs" "$r" "$s" "$dir" "$tmp/layout.ndjson" >"$tmp/native.json"
    python3 -B "$here/compact.py" "$tmp/native.json" "$g" "$tmp/proposed.json" >"$tmp/compact.json"
    cat "$here"/"$g"-proof.part??.xz | xz -dc | cmp - "$tmp/compact.json"
done
cmp "$tmp/proposed.json" <(xz -dc "$here/proposed.json.xz")
python3 -B "$here/map_fields.py" "$s/EXP1603/counts.json" "$tmp/proposed.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1604 8008
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
