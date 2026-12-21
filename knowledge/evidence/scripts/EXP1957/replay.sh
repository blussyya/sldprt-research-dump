#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
if [ "$mode" = original ]; then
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
