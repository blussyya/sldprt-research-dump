#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 6 ]] || {
    printf '%s\n' 'Usage: reproduce_native_attachments.sh FIXTURES MAPS FROZEN_READER SCRIPTS PROOF.xz OUTPUT.json' >&2
    exit 2
}
here="$(cd -- "$(dirname -- "$0")" && pwd -P)"
private="$(mktemp)"
trap 'rm -f "$private"' EXIT
python -B "$here/prepare_native_attachment_points.py" "$1" "$2" "$5" "$private"
node "$here/check_native_attachments.cjs" "$1" "$3" "$4" "$private" > "$6"
