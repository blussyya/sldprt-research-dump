#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
if [ "$mode" = original ]; then
  export INTERSECTION_RESIDUAL="$t/ranges"
  xz -dc "$p/EXP1969/residual.ndjson.xz" > "$INTERSECTION_RESIDUAL"
  INTERSECTION_RESIDUAL_SHA=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["residualSHA256"])' "$p/EXP1969/counts.json")
  test "$INTERSECTION_RESIDUAL_SHA" = 00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  export INTERSECTION_RESIDUAL_SHA
  xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope"
  xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$d/inspect.inc" original >"$t/read.cjs"
  args=("$t/scope" "$t/frames")
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" >"$t/roster"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect.inc" net "$p/EXP1782/net-tail.inc" >"$t/read.cjs"
  args=("$t/roster")
fi
node "$t/read.cjs" "$r" "$p" "$f" "${args[@]}"
