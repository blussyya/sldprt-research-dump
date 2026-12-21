#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); group=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$d/scope.json" net |
    python3 -B "$d/scan.py" > "$t/probe"
cmp "$t/probe" "$d/$group.json"
node "$d/native.cjs" "$r" "$s" "$f" "$t/probe" | cmp - "$d/$group-native.json"
