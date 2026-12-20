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
 node "$here/read_features_selector.cjs" "$1" "$src" "$tmp/membership.json" "$group" |
    python3 -B "$here/check_features_selector.py" "$tmp/membership.json" >"$tmp/$group.json"
 cmp "$tmp/$group.json" <(xz -dc "$here/$group.json.xz")
done
python3 -B "$here/features_native_scope.py" "$tmp/original.json" "$tmp/net.json" >"$tmp/native-scope.json"
cmp "$tmp/native-scope.json" <(xz -dc "$here/native-scope.json.xz")
for group in original net;do
 src=$3; if [ "$group" = net ];then src=$4;fi
 node "$here/check_features_native.cjs" "$1" "$s" "$src" "$tmp/native-scope.json" "$group" |
    cmp - <(xz -dc "$here/native-$group.json.xz")
done
