#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s/EXP1526"/proof.part??.xz | xz -dc >"$tmp/arcs.json"
export BASE="$tmp/arcs.json"
{
    cat "$s/EXP1460/native-input.cjs"
    python3 -B "$here/inject.py" "$s/EXP1526/census.cjs" "$here/read.cjs"
} | node - "$@" "$tmp/membership.json" |
python3 -B "$here/check.py" | cmp - <(xz -dc "$here/proof.json.xz")
