#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
node "$d/read.cjs" "$1" "$2" "$3" "$4" <(xz -dc "$2/EXP1448/checked.json.xz") | python3 -B "$d/audit.py" "$2"
