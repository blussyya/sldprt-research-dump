#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
python3 -B "$d/scope.py" "$s" "$d/original-windows.json" >"$tmp"
node "$d/check.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$tmp" |
  python3 -B "$d/audit.py" "$s" | cmp - "$d/proof.json"
python3 -B "$d/verify_delta.py" "$s" "$d/proof.json" | cmp - "$d/delta.json"
