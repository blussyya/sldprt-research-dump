#!/usr/bin/env bash
set -euo pipefail
W=$(realpath "$1"); mode=$2
D=$(cd "$(dirname "$0")" && pwd); S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
rank=${3:-"$T/rank"}
if [[ $# == 2 ]]; then python3 -B "$S/EXP2181/rank.py" "$S" >"$rank"; fi
python3 -B "$S/EXP2256/audit.py" "$S" "$rank" | cmp - "$S/EXP2256/ledger.json"
python3 -B "$D/check.py" "$S" "$rank" "scope-$mode" >"$T/scope"
F="$W/research"
if [[ $mode == net ]]; then F="$W/net-source/parts"; else [[ $mode == original ]]; fi
node "$S/EXP1570/read_pairs.cjs" "$W/reader-7fc7a2e" "$F" "$T/scope" |
  python3 -B "$D/check.py" "$S" "$rank" "$mode" "$T/scope"
