#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/scope-with-records"
n=$(python3 -B - "$t/scope-with-records" "$t/scope" <<'PY'
import json,sys
a=json.load(open(sys.argv[1])); open(sys.argv[2],'w').write(json.dumps([x['scope'] for x in a]))
print(len(a))
PY
)
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/inspect.inc" original |
  sed "s/counts.verifiedFrames===289/counts.verifiedFrames===$n/" > "$t/read.cjs"
PICK="$t/scope-with-records" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames"
