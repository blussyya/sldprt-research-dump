set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1681/current-scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1670/proof.json.xz" > "$t/prior"
touch "$t/none"
python3 - "$s/EXP1681/check.cjs" "$d/inspect.inc" > "$t/check.cjs" <<'PY'
from pathlib import Path
import sys
s,a=(Path(x).read_text() for x in sys.argv[1:])
k='    const q=inspect(xt,g,t,reference);'
assert s.count(k)==1
print(a+s.replace(k,'    const q=sweepOnly(xt,g,proof);'))
PY
node "$t/check.cjs" "$r" "$s" "$f" "$t/scope" "$t/prior" "$t/none" | python3 "$d/report.py" "$s"
