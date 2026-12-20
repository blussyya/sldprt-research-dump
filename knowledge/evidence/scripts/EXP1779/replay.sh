#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 34 ]; then
    echo 'usage: replay.sh EXP1775_ARGUMENTS EXP1776_DELTA EXP1778_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
python3 -B "$s/EXP1775/extend.py" "${@:1:32}" | cmp - "$s/EXP1775/residual-proof.json"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
