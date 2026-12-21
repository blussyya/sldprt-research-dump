#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
node "$d/read.cjs" "$r" "$s" "$f" "$d/scope.json" |
 python3 -B "$d/check.py" "$s" "$d/scope.json" | cmp - "$d/original.json"
python3 -B "$d/patch.py" "$s" "$d/scope.json" "$d/original.json" "$t/delta.json" |
 cmp - "$d/counts.json"
cmp "$t/delta.json" "$d/delta.json"
