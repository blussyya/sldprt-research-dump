#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" |
  python3 -B "$d/check.py" "$s" | cmp - "$d/proof.json"
