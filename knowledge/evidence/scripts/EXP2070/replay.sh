#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"
bash "$D/read.sh" "$W" | python3 -B "$D/exact.py" "$S" <(xz -dc "$S/EXP1448/checked.json.xz")
