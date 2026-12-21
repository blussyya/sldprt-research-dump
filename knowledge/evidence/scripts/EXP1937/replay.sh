set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=$2
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1763/inspect.inc" >"$t/inspect.inc"
if [ "$mode" = original ]; then
  xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
  xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames.json"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect.inc" original > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope.json" "$t/frames.json" | python3 -B "$d/check.py" "$p" original
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" >"$t/roster.json"
  python3 -B "$p/EXP1763/net-tail.py" "$p/EXP1759/net-tail.inc" >"$t/net-tail.inc"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect.inc" net "$t/net-tail.inc" >"$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source/parts" "$t/roster.json" | python3 -B "$d/check.py" "$p" net
fi
