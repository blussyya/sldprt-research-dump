#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); group=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$d/feature-scope.json" "$group" |
    python3 -B "$d/check.py" "$s" "$d" "$group" > "$t/result"
cmp "$t/result" "$d/$group.json"
if [[ $group == original ]]; then
    node "$d/native.cjs" "$r" "$s" "$f" "$t/result" | cmp - "$d/native.json"
fi
