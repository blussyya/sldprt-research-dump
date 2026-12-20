#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 32 ]; then
    echo 'usage: replay.sh EXP1772_ARGUMENTS EXP1771_DELTA EXP1774_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
python3 -B "$s/EXP1772/extend.py" "${@:1:30}" | cmp - "$s/EXP1772/residual-proof.json"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
