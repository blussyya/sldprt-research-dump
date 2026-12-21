#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"
T=$(mktemp -d); trap 'rm -rf -- "$T"' EXIT
python3 -B "$S/EXP1682/select.py" "$S/EXP1675" >"$T/scope"
node "$S/EXP1682/read.cjs" "$R" "$W/research" "$T/scope" >"$T/visual"
python3 -B "$S/EXP1682/verify.py" "$S" "$W/research" "$T/scope" <"$T/visual" | cmp - "$S/EXP1682/proof.json"
node "$D/atoms.cjs" "$R" "$S" "$W/research" >"$T/native"
python3 -B "$D/verify.py" "$S" "$T/scope" "$T/native" <"$T/visual" | cmp - "$D/proof.json"
python3 -B "$D/propose.py" "$S" "$D" | cmp - "$D/delta.json"
