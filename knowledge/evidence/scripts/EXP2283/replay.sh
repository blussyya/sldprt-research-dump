#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$1"); t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2181/rank.py" "$s" >"$t/rank"
python3 -B "$s/EXP2264/audit.py" "$s" "$t/rank" | cmp - "$s/EXP2264/ledger.json"
python3 -B "$s/EXP2280/propose.py" "$t/rank" "$s/EXP2280" | cmp - "$s/EXP2280/proposal.json"
python3 -B "$d/audit.py" "$s" "$s/EXP2280" | cmp - "$d/ledger.json"
