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
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$t/scope.json" | python3 -B "$d/select.py" "$s" "$mode" "$t/scope.json" >"$t/selected.json"
node "$d/native.cjs" "$r" "$s" "$f" "$t/selected.json" >"$t/proof.json"
if [[ "$mode" == original ]]; then
  cmp "$t/selected.json" "$d/candidates.json"
  python3 -B "$d/propose.py" "$t/scope.json" "$t/proof.json" "$s" | cmp - "$d/delta.json"
else
  cmp "$t/selected.json" "$d/net-candidates.json"
fi
cat "$t/proof.json"
