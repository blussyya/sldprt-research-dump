#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/rebuild-ranking.py" "$s" > "$t/rank"
python3 -B "$d/check.py" "$s" "$t/rank" scope > "$t/scope"
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$t/scope" "$mode" |
    python3 -B "$d/check.py" "$s" "$t/rank" "$mode" | cmp - "$d/$mode.json"
python3 -B "$d/propose.py" "$s" "$d" | cmp - "$d/delta.json"
