#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 14 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS RANGE_DIRECTORY EXP1688_RESIDUAL EXP1697_DELTA EXP1700_DELTA EXP1704_DELTA EXP1709_DELTA EXP1708_DELTA EXP1714_DELTA EXP1715_DELTA EXP1719_DELTA EXP1721_DELTA EXP1725_DELTA EXP1726_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
bash "$s/EXP1722/replay.sh" "${@:1:12}"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
