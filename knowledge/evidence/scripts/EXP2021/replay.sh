#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");orig=$(realpath "$3");net=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B - "$s/EXP186/atlas.json.xz" "$t/originals.json" "$t/original-scope.json" <<'PY'
from pathlib import Path
import json,lzma,sys
p,a,b=map(Path,sys.argv[1:]);h=sorted(json.loads(lzma.decompress(p.read_bytes())))
a.write_text(json.dumps(h,separators=(",",":")))
b.write_text(json.dumps(dict(rows=[[x]for x in h]),separators=(",",":")))
PY
node "$s/EXP1586/read_original.cjs" "$r" "$orig" "$t/original-scope.json" > "$t/original.ndjson"
node "$d/check-older.cjs" "$r" original < "$t/original.ndjson" | cmp - "$d/older-original.json"
node "$s/EXP2014/check.cjs" "$r" net "$t/original-scope.json" < "$t/original.ndjson" | cmp - "$d/width231-original.json"
node "$s/EXP2014/read-net.cjs" "$r" "$net" "$t/originals.json" > "$t/net.ndjson"
node "$d/check-older.cjs" "$r" net < "$t/net.ndjson" | cmp - "$d/older-net.json"
node "$s/EXP2014/check.cjs" "$r" net "$t/original-scope.json" < "$t/net.ndjson" | cmp - "$s/EXP2014/net.json"
python3 -B "$d/propose.py" "$s" "$t/delta.json" | cmp - "$d/counts.json"
cmp "$t/delta.json" "$d/delta.json"
