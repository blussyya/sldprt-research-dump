#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/census.py" "$s/EXP1550" | cmp - "$here/scope.json"
node "$here/read.cjs" "$r" "$o" "$here/scope.json" > "$tmp/direct.ndjson"
xz -dc "$here/proof.json.xz" > "$tmp/proof.json"
python3 -B "$here/check.py" "$s" "$here/scope.json" <"$tmp/direct.ndjson" | cmp - "$tmp/proof.json"
python3 -B "$here/physical.py" "$s" "$o" "$here/scope.json" <"$tmp/direct.ndjson" | cmp - "$here/physical.json"
node "$here/native.cjs" "$r" "$s" "$o" "$tmp/proof.json" | cmp - "$here/native.json"
python3 -B "$here/history.py" "$tmp/proof.json" "$here/native.json" | cmp - "$here/summary.json"
