#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frame-proof.json"
python3 -B "$d/sweep-inspect.py" "$s/EXP1745/read.cjs" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$t/scope.json" "$t/frame-proof.json" |
  python3 -B "$d/periodic.py" "$s/EXP1969/residual.ndjson.xz" "$s/EXP1956/full.json"
