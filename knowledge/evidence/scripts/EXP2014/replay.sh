#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");orig=$(realpath "$3");net=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" "$t/originals.json" <<'PY'
from pathlib import Path
import json,lzma,sys
a,b=map(Path,sys.argv[1:])
b.write_text(json.dumps(sorted(json.loads(lzma.decompress(a.read_bytes()))),separators=(",",":")))
PY
node "$s/EXP1586/read_original.cjs" "$r" "$orig" "$d/scope.json" |
 node "$d/check.cjs" "$r" original "$d/scope.json" | cmp - "$d/original.json"
node "$d/read-net.cjs" "$r" "$net" "$t/originals.json" |
 node "$d/check.cjs" "$r" net "$d/scope.json" | cmp - "$d/net.json"
python3 -B "$d/propose.py" "$s" "$t/delta.json" | cmp - "$d/counts.json"
cmp "$t/delta.json" "$d/delta.json"
