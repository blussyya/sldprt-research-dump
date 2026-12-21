#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); f=$(realpath "$3")
mode=$4; index=$(realpath "$5"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" "$mode" "$index" >"$t/scope.json"
node "$p/EXP1570/read_pairs.cjs" "$r" "$f" "$t/scope.json" >"$t/raw.ndjson"
python3 -B "$p/EXP1570/check_pairs.py" "$t/scope.json" <"$t/raw.ndjson" >"$t/pairs.json"
python3 -B "$d/check.py" "$p" "$mode" "$t/pairs.json" <"$t/raw.ndjson" >"$t/proof.json"
if [[ "$mode" == original ]]; then
  python3 -B "$d/native-scope.py" "$t/proof.json" "$t/pairs.json" >"$t/native-scope.json"
  node "$p/EXP1570/check_native_boxes.cjs" "$r" "$p" "$f" "$t/native-scope.json" | cmp - "$d/native-proof.json"
  python3 -B "$d/propose.py" "$t/proof.json" "$t/scope.json" | cmp - "$d/delta.json"
fi
cat "$t/proof.json"
