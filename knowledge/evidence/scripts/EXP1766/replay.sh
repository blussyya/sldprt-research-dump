#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 28 ]; then
    echo 'usage: replay.sh EXP1760_ARGUMENTS EXP1762_DELTA EXP1763_DELTA EXP1764_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
bash "$s/EXP1760/replay.sh" "${@:1:25}"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
