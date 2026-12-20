#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 1 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$1
python3 -B "$here/extend.py" "$s/EXP1584/manifest.json" "$s/EXP1587/proof.json.xz" "$s/EXP1448/checked.json.xz" |
    cmp - "$here/manifest.json"
