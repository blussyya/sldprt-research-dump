#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$s" "$mode" > "$t/scope.json"
python3 -B "$d/extend.py" "$s" "$mode" "$d/extract.inc" > "$t/inspect.inc"
case "$mode" in
original)
  export RESIDUAL="$t/residual.ndjson" RESIDUAL_SHA=00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  xz -dc "$s/EXP1969/residual.ndjson.xz" > "$RESIDUAL"
  xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect.inc" original |
       sed 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" |
       cat > "$t/private.json"
  ;;
net)
  python3 -B "$d/make-net-tail.py" "$s/EXP1759/net-tail.inc" > "$t/net-tail.inc"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$t/net-tail.inc" > "$t/read.cjs"
  mkdir "$t/net"
  python3 -B - "$t/scope.json" "$w/net-source/parts" "$t/net" <<'PY'
import json,sys
from pathlib import Path
p,src,dst=map(Path,sys.argv[1:])
for q in json.loads(p.read_bytes())['rows']:
    name=q['h']+'.sldprt'
    assert (src/name).is_file()
    (dst/name).symlink_to(src/name)
PY
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$t/net" "$t/scope.json" > "$t/private.json"
  ;;
*) exit 2 ;;
esac
python3 -B "$d/verify.py" "$mode" "$s" "$t/private.json" | cmp - "$d/$mode-proof.json"
