#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/screen.py" "$p" "$p/EXP1945/merged.json.xz" > "$t/roster"
{
 cat "$p/EXP1460/native-input.cjs"
 cat "$d/screen-tail.cjs"
} | node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/roster" | cmp - "$d/types.ndjson"
{
 cat "$p/EXP1460/native-input.cjs"
 sed '/const records=\[\];/,$d' "$p/EXP1589/read.cjs"
 cat "$d/circle-tail.cjs"
} | node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/roster" | cmp - "$d/circles.json"
