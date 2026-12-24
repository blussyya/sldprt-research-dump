#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" != original ] && [ "$3" != net ]; then exit 2; fi
cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" | python3 -B -c 'import sys;sys.stdout.buffer.write(sys.stdin.buffer.read().rstrip(b"\n"))') <(xz -dc "$D/$3.json.xz")
if [ "$3" = original ]; then
  python3 -B - "$S/EXP2546/original.json.xz" "$D/original.json.xz" <<'PY'
import hashlib,json,lzma,sys
from pathlib import Path
a,b=[Path(x).read_bytes() for x in sys.argv[1:]]
assert hashlib.sha256(a).hexdigest()=='04af773b97fe6dd320fb18e5c0521e942840c9b535b3c19229f29973d2abf74c'
A,B=[json.loads(lzma.decompress(x)) for x in (a,b)]
assert len(B['rows'])==2
assert all([h,c,i,473,True,sha,chunks,parsed]in A['rows'] for h,c,i,sha,chunks,parsed,spans in B['rows'])
PY
fi
