#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$w/net-source/parts" "$t"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$t/six" "$t/scope.json" > "$t/streams.ndjson"
node "$d/local.cjs" "$s" "$t/streams.ndjson" "$s/EXP1910/net-proof.json" > "$t/registry.json"
python3 -B "$s/EXP1941/select.py" "$s" /dev/null net < "$t/streams.ndjson" > "$t/fr.json"
python3 -B "$d/check.py" "$s" "$t/streams.ndjson" "$t/registry.json" "$t/fr.json" | cmp - "$d/proof.json"
