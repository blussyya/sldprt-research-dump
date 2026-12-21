set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=$2
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$p/EXP1786/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$d/inject.py" "$t/base" > "$t/inspect"
if [ "$mode" = original ]; then
  xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
  xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
  args=("$t/scope" "$t/frames")
  fixtures="$w/research"
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
  python3 -B "$p/EXP1776/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/tail"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$t/tail" > "$t/read.cjs"
  args=("$t/roster")
  fixtures="$w/net-source/parts"
fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$fixtures" "${args[@]}" | python3 -B "$d/check.py" "$p" "$mode"
