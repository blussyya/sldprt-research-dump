#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" > "$t/scope"
python3 -B "$d/inject.py" "$s/EXP2459/read.cjs" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
python3 -B "$d/check.py" "$s"
