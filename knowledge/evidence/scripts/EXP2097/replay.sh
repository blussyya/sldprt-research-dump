#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"
bash "$S/EXP2084/read.sh" "$W" |
  python3 -B "$D/check.py" "$S" |
  cmp - "$D/proof.json"
