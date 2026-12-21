#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
python3 -B "$d/inject.py" "$s" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$t/roster" |
  python3 -B "$d/check.py" "$s"
