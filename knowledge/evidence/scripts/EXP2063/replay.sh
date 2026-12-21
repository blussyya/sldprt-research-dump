#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); group=$4
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$d/scope.json" "$group" |
    python3 -B "$d/check.py" "$s" "$d" "$group" | cmp - "$d/$group.json"
