#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$1"); e=${2:-"$s/EXP2358"}; p=${3:-"$s/EXP2355/ledger.json"}; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2181/rank.py" "$s" >"$t/rank"
python3 -B "$d/audit.py" "$s" "$e" "$t/rank" "$p" | cmp - "$d/ledger.json"
