#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");f=$(realpath "$3");mode=$4
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
if [[ "$mode" == original ]]; then
    python3 -B "$d/scope.py" "$s" original "$5" >"$t/scope.json"
else
    python3 -B "$d/net-scope.py" "$s" "$f" >"$t/scope.json"
fi
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$t/scope.json" | python3 -B "$d/pose.py" "$mode" "$t/scope.json" >"$t/pose.json"
python3 -B "$d/inject.py" "$s/EXP1594/native_planes.cjs" >"$t/native.cjs"
node "$t/native.cjs" "$r" "$s" "$f" "$t/pose.json" | python3 -B "$d/report.py" >"$t/proof.json"
if [[ "$mode" == original ]]; then
    xz -dc "$s/EXP1908/delta.json.xz" > "$t/prior-delta.json"
    python3 -B "$d/propose.py" "$t/scope.json" "$t/proof.json" "$t/prior-delta.json" | cmp - "$d/delta.json"
    cmp "$t/pose.json" "$d/pose-scope.json"
else
    cmp "$t/pose.json" "$d/net-pose-scope.json"
fi
cat "$t/proof.json"
