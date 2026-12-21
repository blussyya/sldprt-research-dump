#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); n=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/fragment.inc" net "$d/tail.inc" > "$t/list.cjs"
node "$t/list.cjs" "$r" "$p" "$n" "$t/roster" |
  python3 -B "$d/report.py" "$p/EXP1857/net-proof.xz"
