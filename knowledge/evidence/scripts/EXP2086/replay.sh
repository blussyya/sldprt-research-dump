#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
for m in original net; do
  fixtures="$w/research"
  [[ "$m" == original ]] || fixtures="$w/net-source/parts"
  node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$fixtures" "$m" |
    python3 -B "$d/check.py" "$s" | cmp - <(xz -dc "$d/$m.json.xz")
done
