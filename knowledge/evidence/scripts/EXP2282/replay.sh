#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
old=${2:-"$s/EXP2278"}; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
bash "$s/EXP2084/read.sh" "$w" >"$t/input"
python3 -B "$d/cells.py" "$old" <"$t/input" | cmp - "$d/proof.json"
python3 -B "$d/path-controls.py" "$old" "$d/proof.json" <"$t/input" | cmp - "$d/controls.json"
python3 -B "$d/propose.py" "$s" "$old" "$d" | cmp - "$d/ledger.json"
