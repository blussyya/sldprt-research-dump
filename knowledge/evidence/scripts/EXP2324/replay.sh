#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$t"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" > "$t/native"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/native" |
    python3 -B "$d/check.py" "$s" "$t/native" "$t/scope"
