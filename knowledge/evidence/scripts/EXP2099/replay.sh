#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); group=$4
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
if [[ $group == original ]]; then
    pick="$d/scope.json"
else
    [[ $group == net ]]
    pick="$d/original-ids.json"
fi
node "$s/EXP2013/read.cjs" "$r" "$f" "$pick" "$group" |
    python3 -B "$d/check.py" "$s" "$d" "$group" | cmp - "$d/$group.json"
