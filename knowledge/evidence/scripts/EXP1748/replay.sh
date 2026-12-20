#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 22 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS RANGE_DIRECTORY EXP1688_RESIDUAL EXP1697_DELTA EXP1700_DELTA EXP1704_DELTA EXP1709_DELTA EXP1708_DELTA EXP1714_DELTA EXP1715_DELTA EXP1719_DELTA EXP1721_DELTA EXP1725_DELTA EXP1726_DELTA EXP1731_DELTA EXP1733_DELTA EXP1735_DELTA EXP1738_DELTA EXP1741_DELTA EXP1742_DELTA EXP1744_DELTA EXP1745_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
bash "$s/EXP1746/replay.sh" "${@:1:20}"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
