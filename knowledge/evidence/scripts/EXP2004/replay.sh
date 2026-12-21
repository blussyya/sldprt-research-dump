#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");fixtures=$(realpath "$3");mode="$4"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
if [[ "$mode" == original ]]; then input="scope.json.xz";else input="net-scope.json.xz";fi
xz -dc "$d/$input" > "$t/scope.json"
xz -dc "$d/$mode.json.xz" > "$t/expected.json"
node "$s/EXP1990/read-rf.cjs" "$r" "$fixtures" "$t/scope.json" original > "$t/rf.ndjson"
python3 -B "$d/check.py" "$s" "$mode" "$t/scope.json" < "$t/rf.ndjson" | cmp - "$t/expected.json"
if [[ "$mode" == original ]]; then
 python3 -B "$d/inject.py" "$s" > "$t/native.cjs"
 python3 -B "$d/native-inputs.py" "$t/expected.json" < "$t/rf.ndjson" > "$t/target.json"
 node "$t/native.cjs" "$r" "$s" "$fixtures" "$t/target.json" | cmp - <(xz -dc "$d/native-original.json.xz")
fi
