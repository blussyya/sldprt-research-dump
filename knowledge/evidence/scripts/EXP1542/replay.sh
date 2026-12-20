#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cat "$here"/proof.part??.xz >"$tmp/proof.json.xz"
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
for digits in 70 100; do
    { cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
       node - "$@" "$tmp/membership.json" |
       python3 -B "$here/check.py" "$digits" |
       cmp - <(xz -dc "$tmp/proof.json.xz")
done
python3 -B "$here/audit.py" "$tmp/proof.json.xz" | cmp - "$here/summary.json"
