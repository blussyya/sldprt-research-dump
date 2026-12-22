#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
t=$(mktemp); trap 'rm -f "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/read.inc"; } | node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t"
