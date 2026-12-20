#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ] && [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES [EXP1677_DIRECTORY]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
prior=${5:-"$s/EXP1677"}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$prior/proof.json.xz" >"$tmp/previous.json"
xz -dc "$prior/scope.json.xz" >"$tmp/previous-scope.json"
jq -nc --slurpfile src "$tmp/previous-scope.json" --slurpfile p "$tmp/previous.json" '
    [ $p[0].mixedRows[] | select(.strictRefusal == false and .body != 1126) | [.h,.body] ] as $keys
    | [ $src[0][] | select(([.h,.body] as $id | any($keys[]; . == $id))) ]
' | cmp - <(xz -dc "$here/scope.json.xz")
{
    cat "$s/EXP1460/native-input.cjs" "$here/check.cjs"
} | node - "$1" "$2" "$3" "$4" "$prior/selection.json" <(xz -dc "$here/scope.json.xz") |
    cmp - <(xz -dc "$here/proof.json.xz")
