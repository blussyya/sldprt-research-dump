#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 5 ] || [ "$#" -gt 7 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES VERIFIED_RANGE_DIRECTORY EXP1700_DELTA [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); original=$(realpath "$3"); ranges=$(realpath "$4")
prev=$(realpath "$5")
later=$(realpath "${7:-$s}")
(cd "$later" && sha256sum -c "$here/inputs.sha256" >/dev/null)
bash "$later/EXP1693/replay.sh" "$later" "$ranges"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for group in '1670 geometry' '1681 topology' '1685 syntax' '1687 attribute'; do
    read -r id name <<< "$group"
    xz -dc "$later/EXP$id/proof.json.xz" >"$tmp/$name.json"
done
xz -dc "$later/EXP1681/current-scope.json.xz" >"$tmp/scope.json"
python3 -B "$later/EXP1687/inject.py" "$later/EXP1685/check.cjs" "$later/EXP1684/check.cjs" "$tmp/attr.cjs" "$tmp/body.cjs"
python3 -B "$later/EXP1691/inject.py" "$tmp/body.cjs" "$later/EXP1691/inspect.jsinc" >"$tmp/carrier.cjs"
python3 -B "$here/probe.py" "$tmp/carrier.cjs" "$here/inspect.jsinc" "$later/EXP1699/proof.json.xz" >"$tmp/check.cjs"
node "$tmp/check.cjs" "$r" "$s" "$original" "$tmp/scope.json" "$tmp/geometry.json" "$ranges/geometry.ndjson"     "$tmp/topology.json" "$ranges/topology.ndjson" "$tmp/syntax.json" "$ranges/syntax.ndjson"     "$tmp/attribute.json" "$ranges/attributes.ndjson" >"$tmp/raw.json"
python3 -B "$here/report.py" "$later" "$ranges" "$tmp/raw.json" "$prev" "$tmp/delta.json" | cmp - <(xz -dc "$here/proof.json.xz")
sha256sum "$tmp/delta.json" | cut -d' ' -f1 | cmp - "$here/delta.sha256"
if [ "${6:-}" = --ranges ]; then cat "$tmp/delta.json"; fi
