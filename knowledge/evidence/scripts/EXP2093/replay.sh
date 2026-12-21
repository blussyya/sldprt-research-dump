#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
node "$s/EXP2086/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" original |
  python3 -B "$d/check.py" "$s" "$d/outside-scope.json" | cmp - "$d/proof.json"
python3 -B "$d/verify_delta.py" "$s" "$d/proof.json" | cmp - "$d/delta.json"
