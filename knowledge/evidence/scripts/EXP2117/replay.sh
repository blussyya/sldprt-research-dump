#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" > "$t/scope"
{ cat "$p/EXP1460/native-input.cjs"; cat "$d/read.cjs"; } |
node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/scope" | python3 -B "$d/check.py" "$p"
