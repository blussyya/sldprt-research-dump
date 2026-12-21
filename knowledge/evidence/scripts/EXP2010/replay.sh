#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP749/original-historical-guid-owners.json.xz" > "$t/owners"
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$w/research" "$s/EXP2008/scope.json" original > "$t/rf"
node "$d/check.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$s/EXP2008/original.json" "$t/owners" "$t/rf" | cmp - "$d/proof.json"
