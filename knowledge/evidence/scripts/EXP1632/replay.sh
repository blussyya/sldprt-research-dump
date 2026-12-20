#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s/EXP1460/native-input.cjs" "$here/joins.cjs" |
 node - "$@" "$tmp/membership.json" | cmp - "$here/joins-proof.json"
node "$s/EXP1456/read-parameters.cjs" "$@" "$s/EXP1454/membership-input.json" >"$tmp/parameters.ndjson"
for digits in 85 120;do
    python3 -B "$here/compare.py" "$tmp/parameters.ndjson" "$digits" | cmp - "$here/proof.json"
done
for digits in 85 110;do
    python3 -B "$here/closest.py" "$s/EXP1628" "$digits" <"$tmp/parameters.ndjson" |
        cmp - "$here/nearest-$digits.json"
done
