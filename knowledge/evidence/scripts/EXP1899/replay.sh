set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=$2
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1776/inspect.inc" > "$t/check.inc"
if [ "$mode" = original ]; then
  xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
  xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/check.inc" original > "$t/read.cjs"
  python3 - "$t/scope.json" <<'PY2'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]); a=[r for r in json.loads(p.read_bytes()) if r['h'].startswith('5f8e9db3') and r['stream']==0 and r['frame']==0]; assert len(a)==1
p.write_text(json.dumps(a))
PY2
  sed -i 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' "$t/read.cjs"
  args=("$t/scope.json" "$t/frames.json")
  fixtures="$t/original"; mkdir "$fixtures"
  source=$(find "$w/research/test files online" -type f -iname "5f8e9db3*.sldprt"); test -f "$source"
  ln -s "$source" "$fixtures/5f8e9db3.sldprt"
else
  test "$mode" = net
  xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
  python3 -B "$p/EXP1776/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/net-tail.inc"
  python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/check.inc" net "$t/net-tail.inc" > "$t/read.cjs"
  args=("$t/roster.json")
  fixtures="$t/net"; mkdir "$fixtures"
  python3 - "$t/roster.json" "$w/net-source/parts" "$fixtures" <<'PY2'
import json,sys
from pathlib import Path
p,src,dst=map(Path,sys.argv[1:]); x=json.loads(p.read_bytes()); x['rows']=[r for r in x['rows'] if r['group']=='net' and r['h'][:8] in ('0314b484','7920fd2d')]
assert len(x['rows'])==2
p.write_text(json.dumps(x))
for row in x['rows']:
    f=src/(row['h']+'.sldprt'); assert f.is_file()
    (dst/f.name).symlink_to(f)
PY2
fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$fixtures" "${args[@]}" |
python3 -B "$d/check.py" "$p/EXP1812/check.py" "$p/EXP1776/proof.ndjson.xz" "$p/EXP1787/original-proof.json.xz" "$p/EXP1787/net-proof.json.xz"
