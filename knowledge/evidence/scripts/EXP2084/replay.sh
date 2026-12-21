#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf -- "$T"' EXIT
bash "$D/read.sh" "$W" >"$T/native"
python3 -B "$D/exact.py" "$S" <"$T/native" >"$T/proof"
cmp "$T/proof" "$D/proof.json"
python3 -B "$D/controls.py" "$S" "$T/proof" <"$T/native" | cmp - "$D/controls.json"
python3 -B "$D/propose.py" "$S" "$D" | cmp - "$D/delta.json"
