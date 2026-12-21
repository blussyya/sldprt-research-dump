#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$2")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" >"$t/roster.json"
python3 - "$5" "$t/roster.json" <<'PY'
from pathlib import Path
import json,sys
old=Path(sys.argv[1]); p=Path(sys.argv[2])
prior=json.loads(old.read_bytes())
assert len(prior)==1214
lookup={r['h'] for r in prior if r['count'].get('zero plane point withheld')}
q=json.loads(p.read_bytes())
q['rows']=[r for r in q['rows'] if r['h'] in lookup and r.get('native',{}).get('faces')]
assert len(q['rows'])==len(lookup)
p.write_text(json.dumps(q,separators=(',',':')))
PY
{
cat "$p/EXP1460/native-input.cjs"
python3 -B "$d/inject.py" "$p/EXP1589/read.cjs" "$d/inspect.inc"
} | EXP1945_ZERO_ONLY=1 node - "$1" "$p" "$3" "$4" "$t/roster.json"
