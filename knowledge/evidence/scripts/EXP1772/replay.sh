#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 30 ]; then
    echo 'usage: replay.sh EXP1766_ARGUMENTS EXP1767_DELTA EXP1768_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
python3 -B "$s/EXP1766/extend.py" "${@:1:28}" | cmp - "$s/EXP1766/residual-proof.json"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
