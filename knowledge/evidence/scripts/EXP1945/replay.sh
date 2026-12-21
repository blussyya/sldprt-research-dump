#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$2")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" >"$t/membership.json"
{
cat "$p/EXP1460/native-input.cjs"
python3 -B "$d/inject.py" "$p/EXP1589/read.cjs" "$d/inspect.inc"
} | node - "$1" "$p" "$3" "$4" "$t/membership.json"
