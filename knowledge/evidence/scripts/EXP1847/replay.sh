#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); top=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1839/final-proof.xz" >"$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames"
python3 -B "$d/inject.py" "$top/read.cjs" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$t/scope" "$t/frames" | python3 -B "$d/compare.py" "$top/final-topology.json" "$s/EXP1842/final-proof.json"
