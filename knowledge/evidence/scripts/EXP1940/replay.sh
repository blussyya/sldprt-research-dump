set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" "$2" > "$t/join"
xz -dc "$p/EXP1670/scope.json.xz" | python3 -c 'import sys,json; W={tuple(r[:3]) for r in json.load(open(sys.argv[1]))["targets"]}; print(json.dumps([r for r in json.load(sys.stdin) if (r["h"][:8],r["stream"],r["frame"]) in W]))' "$t/join" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" | python3 -c 'import sys,json; W={tuple(r[:3]) for r in json.load(open(sys.argv[1]))["targets"]}; v=json.load(sys.stdin); v["frames"]=[r for r in v["frames"] if (r["h"][:8],r["stream"],r["frame"]) in W]; print(json.dumps(v))' "$t/join" > "$t/frames"
python3 -B "$d/inject.py" "$p/EXP1745/read.cjs" "$t/join" > "$t/read.cjs"
mkdir "$t/fixtures"
python3 - "$w/research/test files online" "$t/fixtures" "$t/join" <<'PY2'
from pathlib import Path
import json,sys
root,dst,index=map(Path,sys.argv[1:])
wanted={r[0] for r in json.loads(index.read_bytes())['targets']}
for h in sorted(wanted):
    [f]=[f for f in root.rglob(h+'*') if f.name.lower().endswith('.sldprt')]
    (dst/(h+'.sldprt')).symlink_to(f)
PY2
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/fixtures" "$t/scope" "$t/frames" |
python3 -B "$d/check.py" "$p/EXP1745/check.py" "$t/join"
