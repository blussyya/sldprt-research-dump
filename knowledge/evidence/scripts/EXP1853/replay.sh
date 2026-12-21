#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
python3 -B "$d/inject.py" "$p/EXP1730/read.cjs" "$d/chain.inc" > "$t/read.cjs"
node "$t/read.cjs" "$r" "$p" "$3" "$t/scope.json" "$t/frames.json" | python3 -B "$d/check.py" "$p/EXP1763/original-proof.json.xz"
