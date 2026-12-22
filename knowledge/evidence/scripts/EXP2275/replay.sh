#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); src=$(realpath "$2"); s=$w/research/knowledge/evidence/scripts
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
(cd "$src"; sha256sum -c SHA256SUMS >/dev/null)
python3 -B "$src/prepare.py" "$s" "$src" "$t"
python3 -B "$d/inject.py" "$s" "$src" "$d/circle.inc" "$t"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$t/inject.py" "$s" "$t"; } > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
  python3 -B "$t/check.py" "$s" "$src/cohort.json" > "$t/result"
sed -n '1p' "$t/result" | cmp - "$src/proof.json"
sed -n '2p' "$t/result"
