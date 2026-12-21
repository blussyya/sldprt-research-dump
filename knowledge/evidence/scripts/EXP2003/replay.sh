#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1998/scope.json.xz" > "$t/scope.json"
xz -dc "$s/EXP1998/original.json.xz" > "$t/pinned-original.json"
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope.json" original > "$t/ordinary.ndjson"
node "$d/strict.cjs" "$s" "$t/pinned-original.json" "$t/ordinary.ndjson" | cmp - "$d/registry-proof.json"
node "$d/exact-lists.cjs" "$s" "$t/pinned-original.json" "$t/ordinary.ndjson" | cmp - <(xz -dc "$d/all-list-proof.json.xz")
