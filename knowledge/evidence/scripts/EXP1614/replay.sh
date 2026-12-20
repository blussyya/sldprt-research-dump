#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
for mode in original net; do
    root=$3; if [ "$mode" = net ]; then root=$4; fi
    node "$here/read_unit_role.cjs" "$1" "$root" "$tmp/membership.json" "$mode" |
        python3 -B "$here/check_unit_properties.py" "$s" >"$tmp/$mode.json"
    cmp "$tmp/$mode.json" <(xz -dc "$here/$mode.json.xz")
done
python3 -B "$here/propose_unit_properties.py" "$s/EXP1612" "$tmp/original.json" |
    cmp - <(xz -dc "$here/delta.json.xz")
