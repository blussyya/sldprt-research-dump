#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ] && [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [--ranges]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$e/scope.json.xz" >"$tmp/scope.json"
if [ "${4:-}" = --ranges ]; then
    node "$e/check.cjs" "$r" "$s" "$o" "$tmp/scope.json" --ranges
else
    node "$e/check.cjs" "$r" "$s" "$o" "$tmp/scope.json" | cmp - <(xz -dc "$e/proof.json.xz")
fi
