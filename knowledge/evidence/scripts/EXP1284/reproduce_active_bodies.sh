#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 3 ]]; then
    printf '%s\n' 'Usage: reproduce_active_bodies.sh READER EVIDENCE_SCRIPTS ROOT...' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
reader=$1
evidence=$2
shift 2
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
node "$here/native_selection.cjs" "$reader" "$evidence" "$@" > "$temp/native.json"
node "$here/compare_saved_controls.cjs" "$reader" "$evidence" "$temp/native.json" "$@" > "$temp/display.json"
python -B "$here/summarize_active_bodies.py" "$temp/native.json" "$temp/display.json"
