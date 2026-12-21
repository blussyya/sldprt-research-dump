#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python "$d/scope.py" "$s/EXP2003/all-list-proof.json.xz" > "$t/scope.json"
cmp "$t/scope.json" "$d/scope.json"
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope.json" original > "$t/rf.ndjson"
python "$d/check.py" "$s" original "$t/scope.json" < "$t/rf.ndjson" > "$t/decoded.json"
node "$s/EXP1998/read-reference-forms.cjs" "$s" "$t/decoded.json" < "$t/rf.ndjson" | cmp - "$d/reader.json"
python "$d/redact.py" "$t/decoded.json" | cmp - "$d/original.json"
python "$d/atlas.py" "$s" "$t/decoded.json" "$t/delta.json" | cmp - "$d/atlas.json"
cmp "$t/delta.json" "$d/delta.json"
