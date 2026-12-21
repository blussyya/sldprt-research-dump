#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); m=$(realpath "$4"); b=$(realpath "$5")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$b/make.py" "$s" "$s/EXP1843" | python3 -B "$d/inject.py" >"$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$f" "$m" | python3 -B "$d/interval.py" "$b/proof.json"
