#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); n=$(realpath "$3")
node "$d/decode.cjs" "$r" "$p" "$n" "$p/EXP1917/proof.json" |
    python3 -B "$d/redact.py" "$p/EXP1917/proof.json"
