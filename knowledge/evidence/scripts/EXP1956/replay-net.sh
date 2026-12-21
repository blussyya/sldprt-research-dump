#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/net.json"
python3 -B "$d/inspect.py" "$s/EXP1745/read.cjs" >"$t/patch.cjs"
python3 -B "$d/net.py" "$t/patch.cjs" "$s/EXP1744/read-net.cjs" >"$t/net.cjs"
node "$t/net.cjs" "$r" "$s" "$f" "$t/net.json" | python3 -B "$d/sweep.py" net | python3 -B "$d/net-report.py"
