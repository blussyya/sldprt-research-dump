#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
h=4d50ad1b984f6035e0a7396d36470c18bbff1b27464f912615976c7f48550605
mkdir "$t/part"
ln -s "$w/net-source/parts/$h.sldprt" "$t/part/$h.sldprt"
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$d/inject.py" "$p" > "$t/check.cjs"
node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$t/part" "$t/roster"
