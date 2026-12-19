#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 6 ]]; then
    printf '%s\n' "Usage: bash $0 FROZEN_READER ORIGINAL ONLINE NEW NET OUTPUT" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$1
original=$2
online=$3
new=$4
net=$5
output=$6
mkdir -p -- "$output"
node "$here/scan_scope.cjs" "$reader" "$original" "$online" "$new" > "$output/original.json"
node "$here/scan_scope.cjs" "$reader" "$net" > "$output/net.json"
node "$here/replay_complete.cjs" "$reader" "$output/original.json" "$output/net.json" \
    "$original" "$online" "$new" "$net" > "$output/closed.json"
python "$here/summarize_mblinkdata.py" "$output/original.json" "$output/net.json" \
    "$output/closed.json" > "$output/summary.json"
xz -6 -c -- "$output/closed.json" > "$output/closed.json.xz"
