#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
bash "$d/read.sh" "$w" > "$t/rows"
xz -dc "$d/rows.json.xz" | cmp - "$t/rows"
python3 -B "$d/summarize.py" < "$t/rows" | cmp - "$d/summary.json"
