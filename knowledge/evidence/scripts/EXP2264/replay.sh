#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);s=$(realpath "$1");t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2181/rank.py" "$s" > "$t/rank"
python3 -B "$s/EXP2256/audit.py" "$s" "$t/rank" | cmp - "$s/EXP2256/ledger.json"
python3 -B "$s/EXP2262/propose.py" "$t/rank" "$s/EXP2262/original.json" | cmp - "$s/EXP2262/proposal.json"
python3 -B "$d/audit.py" "$s" "$t/rank"
