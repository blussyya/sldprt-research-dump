#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
p="$s/EXP2199"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$p/scope.py" "$s" > "$t/scope"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$p/inject.py" "$s" | sed -e 's/N:bits(A)/N:bits(A),X:bits(carrier.values.x_axis)/'; } > "$t/read.cjs"
cp "$p/shared.inc" "$t/shared-source.inc"
{ python3 -B "$d/check-extra.py" "$p/check.py"; cat "$d/try.inc"; } > "$t/check.py"
python3 -B "$t/check.py" <(EXP1945_ZERO_ONLY=0 node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope") <(EXP1945_ZERO_ONLY=1 node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope") "$t/scope"
