#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cat "$s/EXP1552"/proof.part??.xz >"$tmp/bcurve.xz"
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
{ cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
 node - "${@:1:4}" "$tmp/membership.json" |
 python3 -B "$here/check.py" "$tmp/bcurve.xz" |
 cmp - <(xz -dc "$here/proof.json.xz")
