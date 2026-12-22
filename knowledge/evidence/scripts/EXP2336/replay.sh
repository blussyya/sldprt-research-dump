#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p=$(realpath "${2:-$w/research/knowledge/evidence/scripts/EXP2324}")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$p" "$t"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/frames.json" |
    python3 -B "$d/check.py" "$s" "$p/proof.json"
