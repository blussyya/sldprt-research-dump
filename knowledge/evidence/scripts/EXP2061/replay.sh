#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
export CASES="$d/scope.json"
if [[ "${2:-}" == full ]]; then
 { cat "$s/EXP1460/native-input.cjs"; cat "$d/census.inc"; } |
  node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" | cmp - "$CASES"
fi
{ cat "$s/EXP1460/native-input.cjs"; cat "$d/raw.inc"; } |
 node - "$r" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" |
 python3 -B "$d/check.py" "$s/EXP2049/check-cells.py" | cmp - "$d/proof.json"
