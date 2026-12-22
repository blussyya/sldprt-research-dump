#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"; p="$s/EXP2149"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$p/scope.json.xz" > "$t/scope.json"
if [[ $mode == original ]]; then f="$w/research"; else
 f="$w/net-source/parts"
 python3 -B - "$s" <<'PY' > "$t/scope.json"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1]+'/EXP186/atlas.json.xz')))])))
PY
fi
sed 's@|Definition@|(?:swXmlContents\\/)?KeyWords(?:__ZLB)?@g' "$s/EXP2013/read.cjs" > "$t/read.cjs"
python3 -B "$d/patch.py" "$p/check.py" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope.json" "$mode" |
 python3 -B "$t/check.py" "$s" "$mode" "$p/scope.json.xz"
