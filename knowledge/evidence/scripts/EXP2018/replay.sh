#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python -B "$s/EXP2001/scope.py" "$s" > "$t/scope"
{ cat "$s/EXP1460/native-input.cjs"; python -B "$d/inject.py" "$s/EXP2001/check.cjs"; } |
  node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" | cmp - "$d/proof.json"
