#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "${2:-$(dirname "$0")}");w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
node "$d/read.cjs" "$r" "$s" "$w/net-source/parts" |
  python -B "$d/check.py" "$s" | cmp - "$d/proof.json"
