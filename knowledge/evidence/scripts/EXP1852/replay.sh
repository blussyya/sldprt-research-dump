#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frame-proof.json"
node "$s/EXP1745/read.cjs" "$r" "$s" "$f" "$t/scope.json" "$t/frame-proof.json" |
  python3 -B "$d/extend.py" "$s/EXP1745/check.py" "$s/EXP1689/proof.json.xz" "$s/EXP1831/proof.json"
