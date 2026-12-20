#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 4 ] || [ "$#" -gt 6 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES EXP1714_DELTA [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
role=$(realpath "$4")
later=$(realpath "${6:-$s}")
g="$later/EXP1670"; t="$later/EXP1681"; a="$later/EXP1684"; y="$later/EXP1685"; j="$later/EXP1687"; c="$later/EXP1689"; p="$later/EXP1690"; n="$later/EXP1691"; q="$later/EXP1694"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$later" && sha256sum -c "$y/prior-files.sha256" >/dev/null &&
 sha256sum -c "$j/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1698/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1703/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1707/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1712/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1718/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1724/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1729/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1732/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1737/inputs.sha256" >/dev/null && sha256sum -c "$later/EXP1739/inputs.sha256" >/dev/null && sha256sum -c "$e/inputs.sha256" >/dev/null)
xz -dc "$g/scope.json.xz" >"$tmp/base.json"
xz -dc "$g/proof.json.xz" >"$tmp/geometry-proof.json"
xz -dc "$t/proof.json.xz" >"$tmp/topology-proof.json"
xz -dc "$y/proof.json.xz" >"$tmp/syntax-proof.json"
xz -dc "$j/proof.json.xz" >"$tmp/attribute-proof.json"
xz -dc "$p/proof.json.xz" >"$tmp/precision-proof.json"
xz -dc "$n/proof.json.xz" >"$tmp/carrier-proof.json"
xz -dc "$c/proof.json.xz" >"$tmp/chart-proof.json"
xz -dc "$q/proof.json.xz" >"$tmp/generic-proof.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" | cmp - "$t/atlas-audit.json"
python3 -B "$t/verify_atlas.py" "$tmp/base.json" "$later" scope >"$tmp/current.json"
cmp "$tmp/current.json" <(xz -dc "$t/current-scope.json.xz")
python3 -B "$y/verify_later.py" "$tmp/current.json" "$later" | cmp - "$y/static-audit.json"
python3 -B "$later/EXP1698/verify_later.py" "$tmp/current.json" "$later" | cmp - "$later/EXP1698/later-audit.json"
bash "$g/replay.sh" "$r" "$s" "$o" --ranges >"$tmp/geometry.ndjson"
base=("$r" "$s" "$o" "$tmp/current.json" "$tmp/geometry-proof.json" "$tmp/geometry.ndjson")
node "$t/check.cjs" "${base[@]}" --ranges >"$tmp/topology.ndjson"
pass=("${base[@]}" "$tmp/topology-proof.json" "$tmp/topology.ndjson")
node "$y/check.cjs" "${pass[@]}" --ranges >"$tmp/syntax.ndjson"
python3 -B "$j/inject.py" "$y/check.cjs" "$a/check.cjs" "$tmp/attributes.cjs" "$tmp/checked.cjs"
pass+=("$tmp/syntax-proof.json" "$tmp/syntax.ndjson")
node "$tmp/checked.cjs" "${pass[@]}" "$tmp/attributes.cjs" --ranges >"$tmp/attribute.ndjson"
pass+=("$tmp/attribute-proof.json" "$tmp/attribute.ndjson")
node "$p/check.cjs" "${pass[@]}" --ranges >"$tmp/precision.ndjson"
python3 -B "$n/inject.py" "$tmp/checked.cjs" "$n/inspect.jsinc" >"$tmp/carrier.cjs"
node "$tmp/carrier.cjs" "${pass[@]}" --ranges >"$tmp/carrier.ndjson"
pass+=("$tmp/precision-proof.json" "$tmp/precision.ndjson" "$tmp/carrier-proof.json" "$tmp/carrier.ndjson" "$tmp/chart-proof.json")
node "$q/check.cjs" "${pass[@]}" --ranges >"$tmp/generic.ndjson"
pass=("${pass[@]:0:${#pass[@]}-1}" "$tmp/generic-proof.json" "$tmp/generic.ndjson" "$tmp/chart-proof.json")
xz -dc "$later/EXP1698/proof.json.xz" >"$tmp/id-proof.json"
node "$later/EXP1698/check.cjs" "${pass[@]}" --ranges >"$tmp/ids.ndjson"
pass+=("$tmp/id-proof.json" "$tmp/ids.ndjson")
xz -dc "$later/EXP1703/proof.json.xz" >"$tmp/array-proof.json"
node "$later/EXP1703/check.cjs" "${pass[@]}" --ranges >"$tmp/arrays.ndjson"
pass+=("$tmp/array-proof.json" "$tmp/arrays.ndjson")
xz -dc "$later/EXP1707/proof.json.xz" >"$tmp/extended-proof.json"
node "$later/EXP1707/check.cjs" "${pass[@]}" --ranges >"$tmp/extended.ndjson"
pass+=("$tmp/extended-proof.json" "$tmp/extended.ndjson")
xz -dc "$later/EXP1712/proof.json.xz" >"$tmp/definition-proof.json"
node "$later/EXP1712/check.cjs" "${pass[@]}" --ranges >"$tmp/definitions.ndjson"
pass+=("$tmp/definition-proof.json" "$tmp/definitions.ndjson")
xz -dc "$later/EXP1718/proof.json.xz" >"$tmp/loop-face-proof.json"
node "$later/EXP1718/check.cjs" "${pass[@]}" --ranges >"$tmp/loop-face.ndjson"
pass+=("$tmp/loop-face-proof.json" "$tmp/loop-face.ndjson")
xz -dc "$later/EXP1724/proof.json.xz" >"$tmp/attribute-chains-proof.json"
node "$later/EXP1724/check.cjs" "${pass[@]}" "$later/EXP1694/check.cjs" --ranges >"$tmp/attribute-links.ndjson"
pass+=("$tmp/attribute-chains-proof.json" "$tmp/attribute-links.ndjson")
xz -dc "$later/EXP1729/proof.json.xz" >"$tmp/vertex-shell-proof.json"
node "$later/EXP1729/check.cjs" "${pass[@]}" --ranges >"$tmp/vertex-shell-heads.ndjson"
pass+=("$tmp/vertex-shell-proof.json" "$tmp/vertex-shell-heads.ndjson")
xz -dc "$later/EXP1732/proof.json.xz" >"$tmp/type-id-proof.json"
node "$later/EXP1732/check.cjs" "${pass[@]}" --ranges >"$tmp/type-ids.ndjson"
pass+=("$tmp/type-id-proof.json" "$tmp/type-ids.ndjson")
xz -dc "$later/EXP1737/proof.json.xz" >"$tmp/line-sense-proof.json"
node "$later/EXP1737/check.cjs" "${pass[@]}" "$role" --ranges >"$tmp/line-sense.ndjson"
pass+=("$tmp/line-sense-proof.json" "$tmp/line-sense.ndjson")
xz -dc "$later/EXP1739/proof.json.xz" >"$tmp/face-sense-proof.json"
node "$later/EXP1739/check.cjs" "${pass[@]}" --ranges >"$tmp/face-sense.ndjson"
xz -dc "$later/EXP1720/proof.json.xz" >"$tmp/1720-input.json"
pass+=("$tmp/face-sense-proof.json" "$tmp/face-sense.ndjson" "$tmp/1720-input.json" "$later/EXP1730/proof.json")
if [ "${5:-}" = --ranges ]; then
    node "$e/check.cjs" "${pass[@]}" --ranges
else
    node "$e/check.cjs" "${pass[@]}" | cmp - <(xz -dc "$e/proof.json.xz")
fi
