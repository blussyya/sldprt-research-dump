#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1");s=$(realpath "$2"); f=$(realpath "$3");mode=$4
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
if [[ "$mode" == original ]]; then
   sc="$s/EXP1934/scope.json"
   index=$(realpath "$5")
else
   python3 -B "$d/net-scope.py" "$s" "$f" >"$t/net-scope.json"
   sc="$t/net-scope.json"
   index=/dev/null
fi
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$sc" | python3 -B "$d/select.py" "$s" "$index" "$mode" >"$t/candidates.json"
node "$d/native.cjs" "$r" "$s" "$f" "$t/candidates.json" >"$t/native.json"
python3 -B "$d/report.py" "$t/candidates.json" "$t/native.json" | cmp - "$d/summary-$mode.json"
if [[ "$mode" == original ]]; then
   cmp "$t/candidates.json" "$d/candidates.json"
   python3 -B "$d/propose.py" "$t/native.json" "$index" "$s" | cmp - "$d/delta.json"
else
   cmp "$t/candidates.json" "$d/net-candidates.json"
fi
cat "$t/native.json"
