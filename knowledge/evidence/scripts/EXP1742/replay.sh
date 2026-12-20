#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 20 ] || [ "$#" -gt 22 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES VERIFIED_RANGE_DIRECTORY EXP1700_DELTA EXP1704_DELTA EXP1707_RANGE_CACHE EXP1709_DELTA EXP1708_DELTA EXP1712_RANGE_CACHE EXP1714_DELTA EXP1715_DELTA EXP1719_DELTA EXP1721_DELTA EXP1725_DELTA EXP1726_DELTA EXP1731_DELTA EXP1733_DELTA EXP1735_DELTA EXP1738_DELTA [--ranges] [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); original=$(realpath "$3"); ranges=$(realpath "$4")
prev=$(realpath "$5")
fin=$(realpath "$6")
extended=$(realpath "$7")
axial=$(realpath "$8")
vertex=$(realpath "$9")
defs=$(realpath "${10}")
line=$(realpath "${11}")
angle=$(realpath "${12}")
mixed=$(realpath "${13}")
scale=$(realpath "${14}")
shared=$(realpath "${15}")
sp=$(realpath "${16}")
surface=$(realpath "${17}")
domains=$(realpath "${18}")
plane=$(realpath "${19}")
nonplane=$(realpath "${20}")
later=$(realpath "${22:-$s}")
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
python3 -B "$here/inject.py" "$tmp/carrier.cjs" "$here/inspect.jsinc" "$later" "$mixed" "$shared" >"$tmp/check.cjs"
node "$tmp/check.cjs" "$r" "$s" "$original" "$tmp/scope.json" "$tmp/geometry.json" "$ranges/geometry.ndjson"     "$tmp/topology.json" "$ranges/topology.ndjson" "$tmp/syntax.json" "$ranges/syntax.ndjson"     "$tmp/attribute.json" "$ranges/attributes.ndjson" >"$tmp/raw.json"
python3 -B "$here/report.py" "$later" "$ranges" "$tmp/raw.json" "$prev" "$fin" "$extended" "$axial" "$vertex" "$defs" "$line" "$angle" "$mixed" "$scale" "$shared" "$sp" "$surface" "$domains" "$plane" "$nonplane" "$tmp/delta.json" | cmp - <(xz -dc "$here/proof.json.xz")
sha256sum "$tmp/delta.json" | cut -d' ' -f1 | cmp - "$here/delta.sha256"
if [ "${21:-}" = --ranges ]; then cat "$tmp/delta.json"; fi
