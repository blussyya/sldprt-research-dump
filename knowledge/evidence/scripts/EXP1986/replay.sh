#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
printf '%s  %s\n' 34b75ef2c96bc53216c99c1287bb4f1a9fd3ea5f964dcef8afb3eccdb637d532 "$s/EXP1984/proof.json" | sha256sum -c --status
python3 -B "$s/EXP1984/prepare.py" "$s" "$w/net-source/parts" "$t"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$t/six" "$t/scope.json" > "$t/streams.ndjson"
node "$d/aware.cjs" "$s" "$t/streams.ndjson" "$s/EXP1910/net-proof.json" "$s/EXP1984/proof.json" | cmp - "$d/proof.json"
