#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1753/inspect.inc" "$d/extend.inc" > "$t/inspect"
if [ "$4" = original ]; then
  xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
  args=("$t/scope.json" "$t/frames.json")
else
  test "$4" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1753/net-tail.inc" > "$t/read.cjs"
  args=("$t/roster.json")
fi
node "$t/read.cjs" "$r" "$p" "$3" "${args[@]}" | python3 -B "$d/check.py" "$p/EXP1753/$4-proof.json.xz"
