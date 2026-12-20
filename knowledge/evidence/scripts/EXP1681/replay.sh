#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
later=$(realpath "${5:-$s}")
p="$later/EXP1670"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$p/scope.json.xz" >"$tmp/base.json"
xz -dc "$p/proof.json.xz" >"$tmp/geometry-proof.json"
python3 -B "$e/verify_atlas.py" "$tmp/base.json" "$later" | cmp - "$e/atlas-audit.json"
python3 -B "$e/verify_atlas.py" "$tmp/base.json" "$later" scope >"$tmp/current.json"
cmp "$tmp/current.json" <(xz -dc "$e/current-scope.json.xz")
bash "$p/replay.sh" "$r" "$s" "$o" --ranges >"$tmp/geometry.ndjson"
args=("$r" "$s" "$o" "$tmp/current.json" "$tmp/geometry-proof.json" "$tmp/geometry.ndjson")
if [ "${4:-}" = --ranges ]; then
    node "$e/check.cjs" "${args[@]}" --ranges
else
    node "$e/check.cjs" "${args[@]}" | cmp - <(xz -dc "$e/proof.json.xz")
fi
