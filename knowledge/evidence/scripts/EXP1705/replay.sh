#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS VERIFIED_RANGE_DIRECTORY EXP1688_RESIDUAL_NDJSON EXP1697_DELTA EXP1700_DELTA EXP1704_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
bash "$s/EXP1696/replay.sh" "$s" "$2" "$3"
python3 -B "$d/extend.py" "$@" | cmp - "$d/residual-proof.json"
