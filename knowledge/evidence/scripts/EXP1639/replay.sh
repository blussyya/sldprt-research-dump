#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$tmp/membership.json"
for mode in original net; do
    node "$here/read.cjs" "$@" "$tmp/membership.json" "$mode" | cmp - "$here/$mode.json"
done
python -B "$here/compare_bounds.py" "$s" "$here/original.json" "$here/net.json" | cmp - "$here/bounds.json"
