#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
{ cat "$s/EXP1460/native-input.cjs" "$d/inspect.inc" "$d/read.inc"; } |
  node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
  python3 -B "$d/check.py" "$s"
