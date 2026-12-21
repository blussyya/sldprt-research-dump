#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);r=$(realpath "$1");p=$(realpath "$2");q=$(realpath "$3");t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B - "$p/EXP1881/net-proof.xz" "$p/EXP1448/checked.json.xz" "$q" "$t" <<'PY'
import json,lzma,os,sys
from pathlib import Path
proof,lookup,root,tmp=map(Path,sys.argv[1:])
keys={r['h'] for r in json.load(lzma.open(proof)) if any(y["kind"]=="BLENDED_EDGE" and any(z[2]=="BLEND_BOUND" for z in y["rows"]) for y in r.get("rings",[]))}
rows=[r for r in json.load(lzma.open(lookup))['rows'] if r['h'] in keys and r['group']=='net']
assert len(rows)==len(keys)==2
(tmp/'roster.json').write_text(json.dumps({'rows':rows}))
for h in keys:
    source=root/(h+'.sldprt')
    assert source.is_file()
    os.symlink(source,tmp/source.name)
PY
python3 -B "$d/net-inject.py" "$d/inspect.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$r" "$p" "$t" "$t/roster.json"
