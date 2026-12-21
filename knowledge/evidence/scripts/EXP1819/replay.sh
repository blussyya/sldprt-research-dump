set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=${2-original}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [[ "$mode" == original ]]; then
  xz -dc "$p/EXP1681/current-scope.json.xz" > "$t/scope"
  xz -dc "$p/EXP1670/proof.json.xz" > "$t/prior"
  touch "$t/none"
  python3 - "$p/EXP1681/check.cjs" "$d/inspect.inc" > "$t/check.cjs" <<'PY'
from pathlib import Path
import sys
s,a=(Path(x).read_text() for x in sys.argv[1:])
k='    const q=inspect(xt,g,t,reference);'
assert s.count(k)==1
print(a.replace('function inspect(', 'function circleSense(')+s.replace(k,'    const q=circleSense(xt,g);',1))
PY
  node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/prior" "$t/none" |
     python3 -B "$d/report.py" "$mode" "$p/EXP1768/proof.json.xz"
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
  sed 's/b.counts.curves/b.counts.circles/g' "$p/EXP1759/net-tail.inc" > "$t/tail"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect.inc" net "$t/tail" > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster" |
     python3 -B "$d/report.py" "$mode" "$p/EXP1768/proof.json.xz"
fi
