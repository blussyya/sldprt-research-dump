#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
export RESIDUAL=$(realpath "$4") RESIDUAL_SHA="$5"
xz -dc "$6" > "$t/roster.json"
export ROSTER="$t/roster.json"
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/read.cjs"
node "$t/read.cjs" "$r" "$p" "$3" "$t/scope.json" "$t/frames.json"
