#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$s/EXP1491/contact.ndjson.xz" >"$tmp/prior.ndjson"
export OLD=$tmp/prior.ndjson
for digits in 70 100; do
    { cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
      node - "$@" "$tmp/membership.json" | python3 -B "$here/check.py" "$digits" |
      cmp - <(xz -dc "$here/proof.json.xz")
done
python3 -B "$here/audit.py" "$here/proof.json.xz" | cmp - "$here/summary.json"
