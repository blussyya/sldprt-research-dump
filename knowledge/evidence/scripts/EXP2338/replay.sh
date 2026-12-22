#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
bash "$s/EXP2084/read.sh" "$w" | python3 -B "$d/check.py" "$s"
