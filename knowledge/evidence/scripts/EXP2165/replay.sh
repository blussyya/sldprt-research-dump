#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
R="$W/reader-7fc7a2e"
xz -dc "$D/scope.json.xz" >"$T/scope.json"
python -B - "$S" <<'PY' >"$T/originals.json"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1]+'/EXP186/atlas.json.xz')))])))
PY
python -B - "$S" "$D/read.cjs" <<'PY' >"$T/repeat.cjs"
from pathlib import Path
import sys
s=Path(sys.argv[1])/'EXP1593/read_config_drafting.cjs'; a=s.read_text()
reader=Path(sys.argv[2]).read_text()
x=a.index('const appropriate='); z=a.index('\n',x)
p=reader.index('const appropriate='); q=reader.index('\n',p)
a=a[:x]+reader[p:q]+a[z:]
assert '[h,code,rows]' in a
print(a.replace('[h,code,rows]','[h,code,rows,v.history.map(x=>x.version)]'))
PY
node "$D/read.cjs" "$R" "$W/research" "$T/scope.json" original |
    python -B "$D/check.py" "$S" original "$D/scope.json.xz" >"$T/original.json" &
A=$!
node "$T/repeat.cjs" "$R" "$W/research" "$T/scope.json" |
    python -B "$D/check.py" "$S" original "$D/scope.json.xz" >"$T/repeat.json" &
B=$!
node "$D/read.cjs" "$R" "$W/net-source/parts" "$T/originals.json" net |
    python -B "$D/check.py" "$S" net "$D/scope.json.xz" >"$T/net.json" &
C=$!
python -B "$D/atlas.py" "$S" "$D/scope.json.xz" "$D/original.json.xz" >"$T/delta.json" &
E=$!
wait "$A"; wait "$B"; wait "$C"; cmp "$T/original.json" "$T/repeat.json"
cmp "$T/original.json" <(xz -dc "$D/original.json.xz")
cmp "$T/net.json" <(xz -dc "$D/net.json.xz")
wait "$E"
if [ "${2:-}" = --generate-delta ]; then cp "$T/delta.json" "$D/delta.json"
else cmp "$T/delta.json" "$D/delta.json"
fi
