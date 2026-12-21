#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
prior="$p/EXP1849"; exp1826="$p/EXP1826/net.json"
printf "%s\n" "9e969c063baa7838a8cb038fff960627cae011a8739445f5da1771f87f0f16ea  $prior/proof.json" "deb408cade27699dc34d63440f8ab15c2519a16180f19b5f6544d0918bbc3958  $exp1826" | sha256sum -c --status
mkdir "$t/parts"
python3 -B - "$p/EXP1448/checked.json.xz" "$p/EXP1795/proof-v.json.xz" "$w/net-source/parts" "$t" <<'PY'
from pathlib import Path
import json,lzma,sys
p,b,root,t=map(Path,sys.argv[1:])
prior=json.load(lzma.open(b))
wanted={r['h'] for r in prior for e in r['edges'] if all(t[7] is None and t[8] is None for t in e[-1])}
assert sorted(h[:8] for h in wanted)==['0314b484','7920fd2d']
v=json.load(lzma.open(p));v['rows']=[r for r in v['rows'] if r['group']=='net' and r['h'] in wanted]
assert {r['h'] for r in v['rows']}==wanted
(t/'roster').write_text(json.dumps(v))
for h in wanted:(t/'parts'/(h+'.sldprt')).symlink_to(root/(h+'.sldprt'))
PY
python3 -B "$d/extend.py" "$prior/inspect.inc" "$prior/check.py" "$d/bound.inc" "$t"
python3 -B "$prior/inject.py" "$p/EXP1795/inspect.inc" "$p/EXP1802/plane.inc" "$t/inspect.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/parts" "$t/roster" |
python3 -B "$t/check.py" "$p/EXP1795/proof-v.json.xz" "$exp1826" > "$t/out"
sed -n '1p' "$t/out" | cmp - "$prior/proof.json"
sed -n '2p' "$t/out"
