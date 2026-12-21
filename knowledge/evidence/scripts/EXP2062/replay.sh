#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"
xz -dc "$S/EXP1448/checked.json.xz" |
    node "$D/read.cjs" "$W/reader-7fc7a2e" "$S" "$W/research" "$W/net-source/parts" |
    python3 -B "$D/check.py" "$S"
