#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1491_CONTACT.xz EXP1536_PROOF.xz' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$5" >"$tmp/prior.ndjson"
export OLD=$tmp/prior.ndjson
{ cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"; } |
 node - "${@:1:4}" "$tmp/membership.json" | python3 -B "$here/check.py" "$6" |
 cmp - <(xz -dc "$here/proof.json.xz")
