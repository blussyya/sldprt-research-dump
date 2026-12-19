#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 6 ]]; then
    printf '%s\n' 'Usage: reproduce_cone_counts.sh READER EVIDENCE_SCRIPTS NET_PARTS C13_2011 C13_2022 C25_2011' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
node "$here/predict_cone_counts.cjs" "$1" "$3" "$4" "$5" "$6" > "$temp/native.json"
node "$here/score_cone_counts.cjs" "$1" "$2" "$temp/native.json" "$4" "$5" "$6" > "$temp/scored.json"
node "$here/check_cone_state.cjs" "$1" "$2" "$temp/native.json" "$temp/scored.json" "$3"
