#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 5 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FIXTURE_ROOT HISTORY_CHECKOUT READER EVIDENCE_SCRIPTS EXP1284_PROOF [MIRROR...]' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$1
history=$2
reader=$3
evidence=$4
meshless=$5
shift 5
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
python -B "$here/freeze_pairs.py" "$root" "$history" "$@" > "$temp/pairs.json"
node "$here/native_and_display.cjs" "$reader" "$root" "$evidence" "$temp/pairs.json" > "$temp/native.json"
python -B "$here/compare_outputs.py" "$root" "$history" "$temp/pairs.json" "$temp/native.json" "$meshless" "$@"
