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
node "$here/freeze_native.cjs" "$reader" "$root" "$evidence" "$here/labels.json" > native-before-stl.json
node "$here/score_stl.cjs" "$root" "$evidence" native-before-stl.json > measured-diagonals.json
node "$here/check_face_suborder.cjs" "$reader" "$root" "$evidence" native-before-stl.json measured-diagonals.json > local-order.json
node "$here/check_split_rectangles.cjs" "$reader" "$root" native-before-stl.json measured-diagonals.json > excluded-rectangles.json
