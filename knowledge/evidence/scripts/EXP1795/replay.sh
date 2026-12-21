#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect.inc" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$1" "$p" "$3" "$t/roster.json"
