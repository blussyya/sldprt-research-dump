#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);s=$(realpath "$1")
e=${2:-"$s/EXP2428"};v=${3:-"$s/EXP2430"};t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2181/rank.py" "$s" >"$t/rank"
python3 -B "$e/audit.py" "$s" "$e" "$t/rank" | cmp - "$e/proposal.json"
python3 -B "$d/ledger.py" "$s" "$e" "$v" "$t/rank"
