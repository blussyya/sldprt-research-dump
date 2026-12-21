#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); f=$(realpath "$3"); mode=$4; target=${5:-}
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
if [ "$mode" = original ]; then
  python3 -B "$d/inject.py" "$p/EXP1977/inspect.inc" > "$t/inspect.inc"
  export INTERSECTION_RESIDUAL="$t/ranges"
  xz -dc "$p/EXP1969/residual.ndjson.xz" > "$INTERSECTION_RESIDUAL"
  INTERSECTION_RESIDUAL_SHA=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["residualSHA256"])' "$p/EXP1969/counts.json")
  test "$INTERSECTION_RESIDUAL_SHA" = 00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  export INTERSECTION_RESIDUAL_SHA
  xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope"
  xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect.inc" original >"$t/read.cjs"
  args=("$t/scope" "$t/frames")
else
  test "$mode" = net
  python3 -B "$d/inject.py" "$p/EXP1977/inspect.inc" > "$t/inspect.inc"
  xz -dc "$p/EXP1448/checked.json.xz" >"$t/roster"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect.inc" net "$p/EXP1782/net-tail.inc" >"$t/read.cjs"
  if [ -n "$target" ]; then
    python3 -B -c 'import sys,json; p=json.load(open(sys.argv[1])); p["rows"]=[r for r in p["rows"] if r["h"].startswith(sys.argv[2])]; assert len(p["rows"])==1; print(json.dumps(p))' "$t/roster" "$target" > "$t/target"
    args=("$t/target")
  else
    args=("$t/roster")
  fi
fi
node "$t/read.cjs" "$r" "$p" "$f" "${args[@]}" | python3 -B "$d/angular.py" "$p" "$mode" "$target"
