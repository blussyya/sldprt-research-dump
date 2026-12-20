#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
{
    node "$s/EXP1518/read.cjs" "$r" "$o"
    node "$s/EXP1518/read.cjs" "$r" "$n"
} | python3 -B "$here/check.py" "$s" "$s/EXP1524/original.json" "$s/EXP1524/net.json" | cmp - "$here/proof.json"
python3 -B "$here/propose.py" "$here/proof.json" "$s/EXP1533/proposed.json" | cmp - "$here/proposed.json"
