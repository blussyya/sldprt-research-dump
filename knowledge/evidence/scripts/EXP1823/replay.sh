#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [ "${2:-original}" = original ]; then
    xz -dc "$p/EXP1681/current-scope.json.xz" > "$t/scope"
    xz -dc "$p/EXP1670/proof.json.xz" > "$t/prior"
    touch "$t/none"
    python3 -B - "$p/EXP1681/check.cjs" "$d/inspect.inc" > "$t/check.cjs" <<'PY'
from pathlib import Path
import sys
s,x=(Path(p).read_text() for p in sys.argv[1:])
k='    const q=inspect(xt,g,t,reference);'
assert s.count(k)==1
print(x+s.replace(k,'    const q=profileOnly(xt,g);'))
PY
    node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/prior" "$t/none" |
        python3 -B "$d/report.py" original
else
    test "$2" = net
    xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
    sed 's/b.counts.curves/b.counts.allSpun/g' "$p/EXP1759/net-tail.inc" > "$t/tail"
    sed 's/function profileOnly(/function inspect(/' "$d/inspect.inc" > "$t/inspect"
    python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$t/tail" > "$t/check.cjs"
    node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster" |
        python3 -B "$d/report.py" net
fi
