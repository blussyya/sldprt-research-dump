#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); r=$(realpath "$1"); net=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
mkdir "$t/original" "$t/net"
python3 -B - "$s" "$net" "$t" <<'PY'
from pathlib import Path
import json,lzma,sys
s,n,t=map(Path,sys.argv[1:]); old=json.load(lzma.open(s/"EXP1448/checked.json.xz"))
h="0fae4a962161aaddbe89bfd1731ecf6c6aecbabec5fc90aef7f8da458c40e864"
old["rows"]=[r for r in old["rows"] if r["h"]==h and r["group"]=="net" and r["sel"]["selected"]==3]
assert len(old["rows"])==1
(t/"roster").write_text(json.dumps(old,separators=(",",":")))
(t/"net"/(h+".sldprt")).symlink_to(n/(h+".sldprt"))
q=(s/"EXP1589/read.cjs").read_text()
anchor="assert(proof.size===0&&records.length===1214);"
assert q.count(anchor)==1
(t/"read.js").write_text(q.replace(anchor,"assert(proof.size===0&&records.length===1);"))
PY
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$s/EXP1943/inject.py" "$t/read.js" "$s/EXP1943/cells.inc"; } |
  node - "$r" "$s" "$t/original" "$t/net" "$t/roster" |
  python3 -B "$d/target-line.py" "$s"
