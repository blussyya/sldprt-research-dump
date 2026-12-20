#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
for group in original net;do
 src=$3; if [ "$group" = net ];then src=$4;fi
 node "$here/check_typed_window.cjs" "$1" "$s" "$src" "$s/EXP1625/refs-$group.json" >"$tmp/$group.json"
 cmp "$tmp/$group.json" <(xz -dc "$here/$group.json.xz")
done
python3 -B "$here/atlas_window.py" "$s" "$tmp/original.json" | cmp - "$here/atlas-window.json"
