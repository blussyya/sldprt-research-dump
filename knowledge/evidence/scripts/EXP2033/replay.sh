#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$s/EXP1991/rebuild-scope-index.py" "$s" "$t/index.json" >&2
for mode in original net; do
    if [[ $mode == original ]]; then root=$o; else root=$n; fi
    python3 -B "$d/scope.py" "$s" "$mode" "$t/index.json" >"$t/scope.json"
    node "$s/EXP1990/read-rf.cjs" "$r" "$root" "$t/scope.json" original |
       python3 -B "$d/check.py" "$s" "$mode" "$t/scope.json" | cmp - <(xz -dc "$d/$mode.json.xz")
done
python3 -B "$d/propose.py" "$s" "$t/index.json" "$t/delta.json" | cmp - "$d/counts.json"
xz -dc "$d/delta.json.xz" | cmp - "$t/delta.json"
