#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);s=$(realpath "$1");t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2181/rank.py" "$s" > "$t/rank"
python3 -B "$s/EXP2237/audit.py" "$s" "$t/rank" | cmp - "$s/EXP2237/ledger.json"
python3 -B "$s/EXP2243/propose.py" "$t/rank" "$s/EXP2243/original.json" | cmp - "$s/EXP2243/proposal.json"
python3 -B "$d/audit.py" "$s" "$t/rank"
