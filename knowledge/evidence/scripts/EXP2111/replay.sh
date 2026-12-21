#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
node "$d/inspect.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/roster" |
    python3 -B "$d/screen.py" | cmp - "$d/proof.json"
