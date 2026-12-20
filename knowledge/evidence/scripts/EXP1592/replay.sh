#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$s/EXP1587/proof.json.xz" >"$tmp/poly.json"
export POLY=$tmp/poly.json
{
 cat "$s/EXP1460/native-input.cjs"
 python3 -B "$s/EXP1587/inject.py" "$s/EXP1579/inject.py" "$s/EXP1572/inject.py" "$s/EXP1516/census.cjs" "$s/EXP1572/simple.cjs" "$s/EXP1579/check.cjs" "$here/read.cjs"
} | node - "$@" "$tmp/membership.json" | cmp - <(xz -dc "$here/proof.json.xz")
