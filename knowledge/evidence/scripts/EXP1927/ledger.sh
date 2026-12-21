#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/apply.py" "$1" "$t/residual" > "$t/counts"
xz -dc "$d/residual.ndjson.xz" | cmp - "$t/residual"
cat "$t/counts"
