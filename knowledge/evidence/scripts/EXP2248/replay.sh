#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" > "$t/rost"
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/read.inc"; } | ROSTER="$s/EXP2242/proof.json" node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/rost" | python3 -B "$d/check.py"
