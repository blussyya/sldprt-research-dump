#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FROZEN_READER FIXTURE_ROOT EVIDENCE_SCRIPTS OUTPUT_DIR' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$(realpath -- "$1")
root=$(realpath -- "$2")
evidence=$(realpath -- "$3")
mkdir -p "$4"
cd "$4"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
node "$evidence/EXP1297/freeze_native.cjs" "$reader" "$root" "$evidence" "$evidence/EXP1297/labels.json" > "$temp/rectangle-source.json"
node "$here/freeze_source.cjs" "$reader" "$root" "$evidence" "$temp/rectangle-source.json" > "$temp/native-before-stl.json"
node "$here/check_written_order.cjs" "$reader" "$root" "$evidence" "$temp/native-before-stl.json" > checked-orders.json
