#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); orig=$(realpath "$3"); net=$(realpath "$4")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B - "$s/EXP186/atlas.json.xz" "$t/originals.json" "$t/original-scope.json" <<'PY'
from pathlib import Path
import json,lzma,sys
p,a,b=map(Path,sys.argv[1:])
h=sorted(json.loads(lzma.decompress(p.read_bytes())))
a.write_text(json.dumps(h,separators=(",",":")))
b.write_text(json.dumps(dict(rows=[[x] for x in h]),separators=(",",":")))
PY
node "$s/EXP1586/read_original.cjs" "$r" "$orig" "$t/original-scope.json" |
    python3 -B "$d/check.py" "$s" original > "$t/original.json"
node "$s/EXP2014/read-net.cjs" "$r" "$net" "$t/originals.json" |
    python3 -B "$d/check.py" "$s" net > "$t/net.json"
for mode in original net; do
    python3 -B "$d/agree.py" "$s" "$mode" "$t/$mode.json"
    cmp "$t/$mode.json" "$d/$mode.json"
done
