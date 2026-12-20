#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 25 ]; then
    echo 'usage: replay.sh EXP1755_ARGUMENTS EXP1759_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
bash "$s/EXP1755/replay.sh" "${@:1:24}"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
