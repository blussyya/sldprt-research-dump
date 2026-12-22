#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$1")
a=${2:-"$s/EXP2398"}; b=${3:-"$s/EXP2399"}; p=${4:-"$s/EXP2395"}; q=${5:-"$s/EXP2392"}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2181/rank.py" "$s" >"$t/rank"
python3 -B "$d/audit.py" "$s" "$a" "$b" "$t/rank" "$p" "$q" | cmp - "$d/ledger.json"
