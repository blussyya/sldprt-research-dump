#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
bash "$s/EXP2201/replay.sh" "$w" > "$t/native"
cmp "$s/EXP2201/proof.json" "$t/native"
bash "$s/EXP2223/replay.sh" "$w" > "$t/clocks"
cmp "$s/EXP2223/proof.json" "$t/clocks"
python3 -B "$s/EXP2201/prepare.py" "$s" "$t"
node "$s/EXP1619/read_features_selector.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope" original |
    python3 -B "$s/EXP1619/check_features_selector.py" "$t/scope" > "$t/features"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/native" |
    python3 -B "$d/check.py" "$s" "$t/native" "$t/features" "$t/scope"
