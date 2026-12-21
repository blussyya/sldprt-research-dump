#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); scope=$(realpath "$4"); b=$(realpath "$5")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$s" "$scope" "$b" > "$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$f" "$s/EXP1894/final.json"
