#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; prior=${2:-"$p/EXP2432/proof.json"}; echo "b729eafc89c9931d20766996392ca7f4a6fa3f270f344215becc0b0259ec817f  $prior" | sha256sum -c - >/dev/null; ref=${3:-"$p/EXP2434/proof.json"}; echo "8a9170cda7f7ec2d39373bd2e9bd34bbb099b033dd23d7dc8b5402324c1487e6  $ref" | sha256sum -c - >/dev/null; t=$(mktemp -d)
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
python3 -B "$d/inject.py" "$p" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/parts" "$t/roster" |
python3 -B "$d/check.py" "$p" "$prior" "$ref"
