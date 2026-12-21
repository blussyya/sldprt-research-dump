#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); manifest=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/make.py" "$s" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$manifest" | python3 -B "$d/check.py" "$s"
