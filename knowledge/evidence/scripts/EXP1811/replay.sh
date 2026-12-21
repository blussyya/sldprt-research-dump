#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
if [ "${REVERSE_CHAIN:-0}" = 1 ]; then
    python3 -B - "$d/inspect.inc" > "$t/inspect.inc" <<'INNER'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
old='x[1]!==P[(j+1)%P.length][4]'
assert s.count(old)==1
print(s.replace(old,'x[4]!==P[(j+1)%P.length][1]'),end='')
INNER
else
    cp "$d/inspect.inc" "$t/inspect.inc"
fi
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect.inc" original > "$t/read.cjs"
node "$t/read.cjs" "$r" "$p" "$3" "$t/scope.json" "$t/frames.json" | python3 -B "$d/check.py" "$p/EXP1735/proof.json.xz"
