#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
e="$p/EXP1840"; root="$w/net-source"
mkdir "$t/files"
python3 -B "$e/scope.py" "$p" "$root" "$t/files" > "$t/roster.json"
python3 -B "$e/extend.py" "$p/EXP1795/inspect.inc" "$p/EXP1802/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$t/files" "$t/roster.json" | python3 -B "$d/check.py" "$p"
