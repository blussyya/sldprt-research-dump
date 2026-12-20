#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 2 ] && [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER DUMP_FIXTURES [--ranges]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); o=$(realpath "$2")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$e/scope.json.xz" >"$tmp/scope.json"
if [ "${3:-}" = --ranges ]; then
    node "$e/check.cjs" "$r" "$o" "$tmp/scope.json" --ranges
else
    xz -dc "$e/proof.json.xz" >"$tmp/proof.json"
    node "$e/check.cjs" "$r" "$o" "$tmp/scope.json" | cmp - "$tmp/proof.json"
    node "$e/check.cjs" "$r" "$o" "$tmp/scope.json" --ranges |
        python3 -B "$e/propose.py" "$tmp/scope.json" "$tmp/proof.json" 1671 |
        cmp - <(xz -dc "$e/delta.json.xz")
fi
