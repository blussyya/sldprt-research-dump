#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$d" "$t"
{ cat "$s/EXP1460/native-input.cjs" "$d/alias.inc"; } > "$t/alias.cjs"
node "$t/alias.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" >"$t/aliases"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
    python3 -B "$d/check.py" "$s" "$d/cohort.json" "$t/aliases"
