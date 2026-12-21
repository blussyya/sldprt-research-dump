#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); fixtures=$(realpath "$3"); mode="$4"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$d/scope.json.xz" > "$t/scope.json"
xz -dc "$d/$mode.json.xz" > "$t/expected.json"
node "$s/EXP1990/read-rf.cjs" "$r" "$fixtures" "$t/scope.json" "$mode" > "$t/streams.ndjson"
python3 -B "$d/check.py" "$s" "$mode" "$t/scope.json" < "$t/streams.ndjson" | cmp - "$t/expected.json"
node "$d/read-reference-forms.cjs" "$s" "$t/expected.json" < "$t/streams.ndjson" | cmp - "$d/reader-$mode.json"
