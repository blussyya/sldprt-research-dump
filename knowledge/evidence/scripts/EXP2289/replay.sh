#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$1"); t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2181/rank.py" "$s" >"$t/rank"
python3 -B "$s/EXP2286/propose.py" "$t/rank" "$s/EXP2286/original.json" | cmp - "$s/EXP2286/proposal.json"
python3 -B "$d/audit.py" "$s" "$s/EXP2286" "$t/rank" | cmp - "$d/ledger.json"
