#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);r=$(realpath "$1");s=$(realpath "$2");f=$(realpath "$3");mode=$4
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
if [[ "$mode" == original ]]; then
  python3 -B "$d/scope.py" "$s" original "$5" >"$t/scope.json"
else
  python3 -B "$d/net-scope.py" "$s" "$f" >"$t/scope.json"
fi
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$t/scope.json" |
 python3 -B "$d/check.py" "$s" "$mode" "$t/scope.json" >"$t/candidates.json"
if [[ "$mode" == original ]]; then
    cmp "$t/candidates.json" "$d/candidates.json"
    node "$d/native.cjs" "$r" "$s" "$f" "$t/candidates.json" >"$t/native.json"
    python3 -B "$d/propose.py" "$t/native.json" "$t/scope.json" "$s" | cmp - "$d/delta.json"
    cat "$t/native.json"
else
    cat "$t/candidates.json"
fi
