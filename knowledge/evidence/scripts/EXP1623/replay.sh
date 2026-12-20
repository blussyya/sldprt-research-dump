#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
for group in original net;do
 src=$3; if [ "$group" = net ];then src=$4;fi
 node "$here/check_layered_body_sources.cjs" "$1" "$s" "$src" "$tmp/membership.json" "$group" >"$tmp/$group.json"
 cmp "$tmp/$group.json" <(xz -dc "$here/$group.json.xz")
done
python3 -B "$here/propose_layered_membership.py" "$s/EXP1620" "$tmp/original.json" |
    cmp - <(xz -dc "$here/delta.json.xz")
