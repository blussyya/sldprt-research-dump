#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
h=${2:-317b22319db019436e89c12732dc5b0c8c9ca31ea64c434a6c248e47cfaa0ab0}
mkdir "$t/part"
ln -s "$w/net-source/parts/$h.sldprt" "$t/part/$h.sldprt"
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$d/inject.py" "$p" > "$t/check.cjs"
CHECK_TARGET="$h" node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$t/part" "$t/roster"
