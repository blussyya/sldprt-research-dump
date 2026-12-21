#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");f=$(realpath "$3");b=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/make.py" "$s" "$b" > "$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$s/EXP1892/proof.json"
