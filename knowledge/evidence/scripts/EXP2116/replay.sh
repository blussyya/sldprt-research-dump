#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
bash "$d/read.sh" "$w" |
  python3 -B "$d/check.py" "$s/EXP2101/proof.json.xz" | cmp - "$d/proof.json"
