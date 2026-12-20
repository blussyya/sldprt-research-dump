#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
later=$(realpath "${5:-$s}")
g="$later/EXP1670"; t="$later/EXP1681"
(cd "$later" && sha256sum -c "$e/prior-files.sha256" >/dev/null)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$g/scope.json.xz" >"$tmp/base.json"
xz -dc "$g/proof.json.xz" >"$tmp/geometry-proof.json"
xz -dc "$t/proof.json.xz" >"$tmp/topology-proof.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" | cmp - "$t/atlas-audit.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" scope >"$tmp/current.json"
cmp "$tmp/current.json" <(xz -dc "$t/current-scope.json.xz")
python3 -B "$e/verify_later.py" "$tmp/current.json" "$later" | cmp - "$e/static-audit.json"
bash "$g/replay.sh" "$r" "$s" "$o" --ranges >"$tmp/geometry.ndjson"
base=("$r" "$s" "$o" "$tmp/current.json" "$tmp/geometry-proof.json" "$tmp/geometry.ndjson")
node "$t/check.cjs" "${base[@]}" --ranges >"$tmp/topology.ndjson"
args=("${base[@]}" "$tmp/topology-proof.json" "$tmp/topology.ndjson")
if [ "${4:-}" = --ranges ]; then
    node "$e/check.cjs" "${args[@]}" --ranges
else
    node "$e/check.cjs" "${args[@]}" | cmp - <(xz -dc "$e/proof.json.xz")
fi
