#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
node "$d/read.cjs" "$1" "$s" "$3" "$4" "$t/roster" | python3 -B "$d/check.py" "$s"
