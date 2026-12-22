#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
mkdir "$t/parts"
python3 -B - "$p/EXP1448/checked.json.xz" "$w/net-source/parts" "$t" <<'PY'
from pathlib import Path
import json,lzma,sys
prior,root,t=map(Path,sys.argv[1:])
v=json.load(lzma.open(prior));v['rows']=[r for r in v['rows'] if r['group']=='net' and r['h'][:8] in ('cfc0b4f6','f137df5a')]
assert len(v['rows'])==2 and all(r['code']==3400 for r in v['rows'])
(t/'roster').write_text(json.dumps(v))
for r in v['rows']:
    h=r['h'];(t/'parts'/(h+'.sldprt')).symlink_to(root/(h+'.sldprt'))
PY
python3 -B "$p/EXP1841/inject.py" "$p/EXP1795/inspect.inc" "$p/EXP1841/tolerances.inc" "$p/EXP1802/plane.inc" > "$t/base"
python3 -B "$p/EXP1844/extend.py" "$t/base" > "$t/cylinder"
python3 -B "$p/EXP1859/extend.py" "$t/cylinder" "$p/EXP1802/plane.inc" "$p/EXP1859/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
python3 -B "$d/inject.py" "$p/EXP1859/check.py" "$d/charts.inc" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/parts" "$t/roster" |
python3 -B "$t/check.py" "$p/EXP1795/proof-v.json.xz" "$p/EXP1826/net.json" "$p/EXP1844/check.py" "$p/EXP1844/proof.json" > "$t/results"
sed -n '1p' "$t/results" | cmp - "$p/EXP1859/proof.json"
sed -n '2p' "$t/results"
