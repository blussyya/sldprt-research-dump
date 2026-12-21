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
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$t/scope.json" >"$t/raw.ndjson"
python3 -B "$s/EXP1570/check_pairs.py" "$t/scope.json" <"$t/raw.ndjson" >"$t/pairs.json"
python3 -B "$s/EXP1908/check.py" "$s" "$mode" "$t/pairs.json" <"$t/raw.ndjson" >"$t/history.json"
cmp "$t/history.json" "$d/history-$mode.json"
node "$d/native.cjs" "$r" "$s" "$f" "$t/pairs.json" >"$t/native.json"
python3 -B "$d/report.py" "$mode" "$t/native.json" "$t/scope.json" "$s" | cmp - "$d/summary-$mode.json"
cat "$t/native.json"
