#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
bash "$d/replay.sh" "$@" > "$t/nonzero.json"
bash "$d/replay-zero-origins.sh" "$@" "$t/nonzero.json" > "$t/zero.json"
python3 -B "$d/merge.py" "$t/nonzero.json" "$t/zero.json"
