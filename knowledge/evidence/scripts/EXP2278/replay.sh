#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
bash "$s/EXP2084/read.sh" "$w" >"$t/input"
python3 -B "$d/census.py" "$s" <"$t/input" >"$t/census"
cmp "$t/census" "$d/proof.json"
python3 -B "$d/plane.py" "$t/census" <"$t/input" >"$t/plane"
cmp "$t/plane" "$d/plane-final.json"
python3 -B "$d/cross.py" "$t/census" "$t/plane" <"$t/input" | cmp - "$d/cross.json"
python3 -B "$d/propose.py" "$s" "$d" | cmp - "$d/ledger.json"
