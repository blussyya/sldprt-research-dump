#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 5 ]] || {
    printf '%s\n' 'Usage: reproduce_parameter_attachments.sh FIXTURES MAPS SOURCE.xz FROZEN_READER OUT' >&2
    exit 2
}
here="$(cd "$(dirname "$0")" && pwd)"
fixture="$1"
maps="$2"
source="$3"
reader="$4"
out="$5"
private="$(mktemp)"
trap 'rm -f "$private"' EXIT
mkdir -p "$out"
python -B "$here/check_dimension_attachment_pairs.py" "$fixture" "$maps" "$source" "$out/pairs.json" "$private"
python -B "$here/check_attachment_dimension_units.py" "$fixture" "$maps" "$out/pairs.json" "$out/units.json"
python -B "$here/check_angle_attachments.py" "$fixture" "$maps" "$out/pairs.json" "$out/units.json" "$out/angle.json"
node "$here/check_native_dimension_attachments.cjs" "$fixture" "$maps" "$reader" "$private" > "$out/native.json"
