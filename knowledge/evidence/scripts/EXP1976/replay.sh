#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$p" > "$t/scope"
{ cat "$p/EXP1460/native-input.cjs"; cat "$d/inspect.cjs"; } |
 node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/scope" > "$t/screen"
xz -dc "$d/screen.json.xz" | cmp - "$t/screen"
python3 -B "$d/select-raw.py" "$p" "$t/scope" "$t/screen" > "$t/raw-scope"
{ cat "$p/EXP1460/native-input.cjs"; cat "$d/raw.cjs"; } |
 node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/raw-scope" | cmp - "$d/raw-control.json"
