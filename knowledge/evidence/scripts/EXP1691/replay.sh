#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 3 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
later=$(realpath "${5:-$s}")
g="$later/EXP1670"; t="$later/EXP1681"; a="$later/EXP1684"; e="$later/EXP1685"; b="$later/EXP1687"
(cd "$later" && sha256sum -c "$e/prior-files.sha256" >/dev/null)
(cd "$later" && sha256sum -c "$b/inputs.sha256" >/dev/null)
(cd "$later" && sha256sum -c "$here/inputs.sha256" >/dev/null)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$g/scope.json.xz" >"$tmp/base.json"
xz -dc "$g/proof.json.xz" >"$tmp/geometry-proof.json"
xz -dc "$t/proof.json.xz" >"$tmp/topology-proof.json"
xz -dc "$e/proof.json.xz" >"$tmp/syntax-proof.json"
xz -dc "$b/proof.json.xz" >"$tmp/attribute-proof.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" | cmp - "$t/atlas-audit.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" scope >"$tmp/current.json"
cmp "$tmp/current.json" <(xz -dc "$t/current-scope.json.xz")
python3 -B "$e/verify_later.py" "$tmp/current.json" "$later" | cmp - "$e/static-audit.json"
bash "$g/replay.sh" "$r" "$s" "$o" --ranges >"$tmp/geometry.ndjson"
base=("$r" "$s" "$o" "$tmp/current.json" "$tmp/geometry-proof.json" "$tmp/geometry.ndjson")
node "$t/check.cjs" "${base[@]}" --ranges >"$tmp/topology.ndjson"
pass=("${base[@]}" "$tmp/topology-proof.json" "$tmp/topology.ndjson")
node "$e/check.cjs" "${pass[@]}" --ranges >"$tmp/syntax.ndjson"
python3 -B "$b/inject.py" "$e/check.cjs" "$a/check.cjs" "$tmp/attributes.cjs" "$tmp/local.cjs"
node "$tmp/local.cjs" "${pass[@]}" "$tmp/syntax-proof.json" "$tmp/syntax.ndjson" "$tmp/attributes.cjs" --ranges >"$tmp/attributes.ndjson"
python3 -B "$here/inject.py" "$tmp/local.cjs" "$here/inspect.jsinc" >"$tmp/check.cjs"
args=("${pass[@]}" "$tmp/syntax-proof.json" "$tmp/syntax.ndjson" "$tmp/attribute-proof.json" "$tmp/attributes.ndjson")
if [ "${4:-}" = --ranges ]; then
    node "$tmp/check.cjs" "${args[@]}" --ranges
else
    node "$tmp/check.cjs" "${args[@]}" | cmp - <(xz -dc "$here/proof.json.xz")
fi
