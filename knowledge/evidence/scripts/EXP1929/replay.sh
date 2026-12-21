#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$s/EXP1796/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$d/inject.py" "$s/EXP1783/inspect.inc" > "$t/inspect"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
python3 - "$t/scope" "$3" "$t" <<'PY2'
from pathlib import Path
import json,sys
p,src,t=map(Path,sys.argv[1:])
a=[r for r in json.loads(p.read_bytes()) if r['h'].startswith('3c4752f1') and r['stream']==0 and r['frame']==0]
assert len(a)==1; p.write_text(json.dumps(a))
[tgt]=[f for f in src.rglob('3c4752f1*') if f.name.lower().endswith('.sldprt')]
(t/'fixtures').mkdir(); (t/'fixtures'/'3c4752f1.sldprt').symlink_to(tgt.resolve())
PY2
sed -i 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' "$t/read.cjs"
node "$t/read.cjs" "$1" "$s" "$t/fixtures" "$t/scope" "$t/frames" |
  python3 -B "$d/check.py" "$s" "$s/EXP1783/original.json" "$s/EXP1796/proof.json"

