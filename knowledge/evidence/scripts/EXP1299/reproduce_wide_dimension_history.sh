#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 6 ]] || {
    printf '%s\n' 'Usage: reproduce_wide_dimension_history.sh FIXTURES MAPS READER SCRIPTS POINT-PROOF.xz OUTPUT.json' >&2
    exit 2
}
here="$(cd -- "$(dirname -- "$0")" && pwd -P)"
private="$(mktemp)"
trap 'rm -f "$private"' EXIT
python -B "$here/../EXP1296/prepare_native_attachment_points.py" "$1" "$2" "$5" "$private"
node "$here/check_wide_dimension_history.cjs" "$1" "$3" "$4" "$private" > "$6"
