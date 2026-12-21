#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); m=$(realpath "$4"); e=$(realpath "$5")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/make.py" "$s" "$e" >"$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$f" "$m"
