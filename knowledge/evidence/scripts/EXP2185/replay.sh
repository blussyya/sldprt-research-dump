#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
node "$d/read.cjs" "$1" "$2" "$3" | python3 -B "$d/check.py" "$2"
