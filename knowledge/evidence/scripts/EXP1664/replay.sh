#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
node "$e/wire-frames.cjs" "$r" "$o" |
    python3 -B "$e/check_wires.py" "$s/EXP1458/proof.json" | cmp - "$e/wires.json"
node "$e/census.cjs" "$r" "$s" "$o" "$n" | cmp - "$e/census.json"
