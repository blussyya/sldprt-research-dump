#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ] && [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES [EXP1672_DIRECTORY]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
prior=${5:-"$s/EXP1672"}
cmp "$here/selection.json" "$prior/scope.json"
xz -dc "$prior/inventory.json.xz" |
    jq -c '[.[]|select(.kind=="sheet" and any(.faces[];.kind!="PLANE"))]' |
    cmp - <(xz -dc "$here/scope.json.xz")
{
    cat "$s/EXP1460/native-input.cjs" "$here/check.cjs"
} | node - "$1" "$2" "$3" "$4" "$here/selection.json" <(xz -dc "$here/scope.json.xz") |
    cmp - <(xz -dc "$here/proof.json.xz")
