#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$d/net-inject.py" "$p/EXP1753/inspect.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1753/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$r" "$p" "$3" "$t/roster.json" | python3 -B "$d/net-check.py" "$p/EXP1753/net-proof.json.xz"
