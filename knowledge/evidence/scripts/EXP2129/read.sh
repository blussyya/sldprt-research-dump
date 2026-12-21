#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/expect"
python3 -B - "$s/EXP1670/scope.json.xz" "$t/expect" > "$t/scope" <<'PY'
import json,lzma,sys
q={tuple(r[:3]) for r in json.load(open(sys.argv[2]))}
r=[z for z in json.loads(lzma.open(sys.argv[1]).read()) if (z['h'],z['stream'],z['frame']) in q]
assert len(r)==1
print(json.dumps(r))
PY
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/inspect.inc" original |
  sed 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' > "$t/read.cjs"
PICK="$t/expect" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames"
