#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
mode=
if [ "${4:-}" = --ranges ]; then
    mode=--ranges
    later=$(realpath "${5:-$s}")
else
    later=$(realpath "${4:-$s}")
fi
g="$later/EXP1670"; t="$later/EXP1681"; y="$later/EXP1685"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$later" && sha256sum -c "$y/prior-files.sha256" >/dev/null && sha256sum -c "$e/inputs.sha256" >/dev/null)
xz -dc "$g/scope.json.xz" >"$tmp/base.json"
xz -dc "$g/proof.json.xz" >"$tmp/geometry-proof.json"
xz -dc "$t/proof.json.xz" >"$tmp/topology-proof.json"
xz -dc "$y/proof.json.xz" >"$tmp/syntax-proof.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" | cmp - "$t/atlas-audit.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" scope >"$tmp/current.json"
cmp "$tmp/current.json" <(xz -dc "$t/current-scope.json.xz")
python3 -B "$y/verify_later.py" "$tmp/current.json" "$later" >"$tmp/later.json"
cmp "$tmp/later.json" "$e/later-audit.json"
cmp "$tmp/later.json" "$y/static-audit.json"
bash "$g/replay.sh" "$r" "$s" "$o" --ranges >"$tmp/geometry.ndjson"
args=("$r" "$s" "$o" "$tmp/current.json" "$tmp/geometry-proof.json" "$tmp/geometry.ndjson")
node "$t/check.cjs" "${args[@]}" --ranges >"$tmp/topology.ndjson"
args+=("$tmp/topology-proof.json" "$tmp/topology.ndjson")
node "$y/check.cjs" "${args[@]}" --ranges >"$tmp/syntax.ndjson"
args+=("$tmp/syntax-proof.json" "$tmp/syntax.ndjson")
if [ "$mode" = --ranges ]; then
    node "$e/check.cjs" "${args[@]}" --ranges
else
    node "$e/check.cjs" "${args[@]}" | cmp - <(xz -dc "$e/proof.json.xz")
fi
