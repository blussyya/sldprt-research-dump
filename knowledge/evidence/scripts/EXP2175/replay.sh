#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s";sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" > "$t/scope"
node "$d/check.cjs" "$w/reader-7fc7a2e" "$t/scope" "$s/EXP2082/inventory.json" "$w/research" "$w/net-source/parts" | cmp - "$d/directory.json"
python3 -B "$d/audit.py" "$s" "$d/directory.json" | cmp - "$d/proof.json"
