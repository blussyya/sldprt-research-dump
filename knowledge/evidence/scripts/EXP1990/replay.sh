#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); fixtures=$(realpath "$3"); mode="$4"
node "$d/read-rf.cjs" "$r" "$fixtures" "$d/scope.json" "$mode" |
    python3 -B "$d/check.py" "$s" "$mode" "$d/scope.json" |
    cmp - "$d/$mode.json"
