#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf -- "$T"' EXIT
python3 -B "$D/inject.py" "$S/EXP2061/raw.inc" > "$T/check.inc"
xz -dc "$S/EXP1670/scope.json.xz" > "$T/scope.json"
xz -dc "$S/EXP1688/proof.json.xz" > "$T/baseline.json"
python3 -B "$S/EXP1753/inject.py" "$S/EXP1730/read.cjs" "$T/check.inc" original > "$T/read.cjs"
node "$T/read.cjs" "$W/reader-7fc7a2e" "$S" "$W/research" "$T/scope.json" "$T/baseline.json"
