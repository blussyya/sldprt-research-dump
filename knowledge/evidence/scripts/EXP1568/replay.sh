#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES NATIVE_PROPER_CUT_PROOF.json' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
{ cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
 node - "${@:1:4}" "$tmp/membership.json" |
 python3 -B "$here/check.py" "$5" |
 cmp - <(xz -dc "$here/proof.json.xz")
python3 -B "$here/audit.py" "$here/proof.json.xz" | cmp - "$here/summary.json"
