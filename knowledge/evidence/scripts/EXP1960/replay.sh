#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
h=4c53211d78edf453e8f54bd6e87db5282c856be032701d774522eb0c6e098f13
mkdir "$t/part"
ln -s "$w/net-source/parts/$h.sldprt" "$t/part/$h.sldprt"
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$d/inject.py" "$p" > "$t/check.cjs"
node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$t/part" "$t/roster"
