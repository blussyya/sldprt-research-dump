#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" |
  python3 -B -c 'import sys,json; a=[x for x in json.load(sys.stdin) if x["h"].startswith(("10459a56","3c4752f1")) and x["stream"]==0 and x["frame"]==0]; assert len(a)==2; print(json.dumps(a))' > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/check.inc" original |
  sed 's/counts.verifiedFrames===289/counts.verifiedFrames===2/' > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames"
