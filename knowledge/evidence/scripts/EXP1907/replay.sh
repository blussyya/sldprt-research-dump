#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); n=$(realpath "$3")
node "$d/read.cjs" "$r" "$p" "$n" "$d/roster.json" | python3 -B "$d/check.py" "$p"
