#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
p="$s/EXP2183"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" | jq '{rows:[.rows[]|select(.h|startswith("5f8e9db3"))]}' > "$t/roster"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$p/inject.py" "$s" "$p" | python3 -B "$d/augment.py" "$s"; } > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$d" "$t/roster" | python3 -B "$d/check.py" "$s"
