#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); mode=$4
(cd "$p" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1776/inspect.inc" > "$t/check.inc"
if [ "$mode" = original ]; then
  xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/check.inc" original > "$t/read.cjs"
  args=("$t/scope.json" "$t/frames.json")
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
  python3 -B "$p/EXP1776/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/net-tail.inc"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/check.inc" net "$t/net-tail.inc" > "$t/read.cjs"
  args=("$t/roster.json")
fi
node "$t/read.cjs" "$r" "$p" "$3" "${args[@]}" | python3 -B "$d/check.py" "$p/EXP1776/proof.ndjson.xz" "$mode"
