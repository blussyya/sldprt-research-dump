set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=${2-original}
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1767/inspect-$mode.inc" > "$t/inspect"
if [[ "$mode" == original ]]; then
  xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
  xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
  args=("$w/research" "$t/scope" "$t/frames")
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1767/net-tail.inc" > "$t/read.cjs"
  args=("$w/net-source" "$t/roster")
fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "${args[@]}" |
python3 -B "$d/report.py" "$p/EXP1767/$mode-proof.json.xz" "$p/EXP1777/$mode-proof.json.xz" "$mode"
