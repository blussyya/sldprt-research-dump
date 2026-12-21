#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
prior="$p/EXP1841"
echo "cebf40e0ff4cab9b2087ebe52b8e992108bbf2655497362ea01274619d0c9df1  $prior/proof.json" | sha256sum -c --status
mkdir "$t/parts"
python3 -B - "$p/EXP1448/checked.json.xz" "$prior/proof.json" "$w/net-source/parts" "$t" <<'PY'
from pathlib import Path
import json,lzma,sys
a,b,root,t=map(Path,sys.argv[1:])
wanted={x[0] for x in json.loads(b.read_text())['rows']}
assert len(wanted)==6
v=json.load(lzma.open(a))
v['rows']=[r for r in v['rows'] if r['group']=='net' and r['h'] in wanted]
assert {r['h'] for r in v['rows']}==wanted
(t/'roster').write_text(json.dumps(v))
for h in wanted:(t/'parts'/(h+'.sldprt')).symlink_to(root/(h+'.sldprt'))
PY
python3 -B "$prior/inject.py" "$p/EXP1795/inspect.inc" "$prior/tolerances.inc" "$p/EXP1802/plane.inc" > "$t/base"
python3 -B "$d/extend.py" "$t/base" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/parts" "$t/roster" |
python3 -B "$d/check.py" "$p/EXP1795/proof-v.json.xz" "$prior/proof.json"
