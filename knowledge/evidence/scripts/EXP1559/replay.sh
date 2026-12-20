#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$here"/proof.part??.xz >"$tmp/proof.xz"
{ cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
    node - "$@" "$tmp/membership.json" |
    python3 -B "$here/check.py" |
    cmp - <(xz -dc "$tmp/proof.xz")
python3 -B "$here/audit.py" "$s/EXP1556/proof.json.xz" "$tmp/proof.xz" | cmp - "$here/summary.json"
