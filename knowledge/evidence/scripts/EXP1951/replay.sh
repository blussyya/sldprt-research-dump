#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
mkdir "$t/parts"
python3 -B - "$p/EXP1448/checked.json.xz" "$(realpath "$3")" "$t" <<'PY'
from pathlib import Path
import json,lzma,sys
prior,root,t=map(Path,sys.argv[1:])
v=json.load(lzma.open(prior));v['rows']=[r for r in v['rows'] if r['group']=='net' and r['h'][:8] == 'f3a02390']
assert len(v['rows'])==1 and all(r['code']==7000 for r in v['rows'])
(t/'roster').write_text(json.dumps(v))
for r in v['rows']:
    h=r['h'];(t/'parts'/(h+'.sldprt')).symlink_to(root/(h+'.sldprt'))
PY
python3 -B "$p/EXP1841/inject.py" "$p/EXP1795/inspect.inc" "$p/EXP1841/tolerances.inc" "$p/EXP1802/plane.inc" > "$t/base"
python3 -B "$p/EXP1844/extend.py" "$t/base" > "$t/cylinder"
python3 -B "$d/extend.py" "$t/cylinder" "$p/EXP1802/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$(realpath "$1")" "$p" "$t/parts" "$t/roster" |
python3 -B "$d/check.py" "$p/EXP1795/proof-v.json.xz" "$p/EXP1844/check.py" "$p/EXP1844/proof.json"
