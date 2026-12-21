#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/ranking.py" "$s" > "$t/rank"
python3 -B "$d/check.py" "$s" "$t/rank" scope > "$t/scope"
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$t/scope" "$mode" |
    python3 -B "$d/check.py" "$s" "$t/rank" "$mode" | cmp - "$d/$mode.json"
if [[ $mode == original ]]; then
    node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$t/scope" original |
        python3 -B "$d/check.py" "$s" "$t/rank" native-input > "$t/input"
    node "$d/native.cjs" "$r" "$s" "$f" "$t/input" | cmp - "$d/native.json"
fi
python3 -B "$d/propose.py" "$d" | cmp - "$d/delta.json"
