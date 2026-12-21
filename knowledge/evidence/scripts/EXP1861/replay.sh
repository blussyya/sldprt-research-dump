#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
prior="$p/EXP1859"
echo "347d7d04c5b1898b34b77f467999f17f09c2988667919ba255d9f1ef1eb3c1a9  $prior/proof.json" | sha256sum -c --status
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
python3 -B "$prior/extend.py" "$t/cylinder" "$p/EXP1802/plane.inc" "$prior/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
python3 -B "$d/extend.py" "$prior/check.py" "$d/cells.inc" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/parts" "$t/roster" |
python3 -B "$t/check.py" "$p/EXP1795/proof-v.json.xz" "$p/EXP1826/net.json" "$p/EXP1844/check.py" "$p/EXP1844/proof.json" > "$t/out"
sed -n '1p' "$t/out" | cmp - "$prior/proof.json"
sed -n '2p' "$t/out"
