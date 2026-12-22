#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);s=$(realpath "$1");t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2181/rank.py" "$s" > "$t/rank"
python3 -B "$s/EXP2249/audit.py" "$s" "$t/rank" | cmp - "$s/EXP2249/ledger.json"
python3 -B "$s/EXP2250/propose.py" "$t/rank" "$s/EXP2250/original.json" | cmp - "$s/EXP2250/proposal.json"
python3 -B "$d/audit.py" "$s" "$t/rank"
