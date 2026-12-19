#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 6 ]]; then
    printf '%s\n' 'Usage: reproduce.sh FIXTURES MAPS FROZEN_READER SCRIPTS EXP1296-POINT-PROOF.xz OUTPUT.json' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
private=$(mktemp)
trap 'rm -f "$private"' EXIT
python -B "$here/prepare_edge_witness.py" "$1" "$2" "$5" "$private"
node "$here/check_native_edge_feature.cjs" "$1" "$3" "$4" "$private" > "$6"
