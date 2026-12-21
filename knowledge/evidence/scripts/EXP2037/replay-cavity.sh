#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
{ cat "$p/EXP1460/native-input.cjs"; sed -n '/^const BITS=/,/^const zero=/p' "$p/EXP1589/read.cjs"; cat "$d/cavity.inc"; } |
node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" <(xz -dc "$p/EXP1448/checked.json.xz") <(python3 -B "$d/cavity-scope.py" "$p")
