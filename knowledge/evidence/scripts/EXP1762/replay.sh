#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 29 ] || [ "$#" -gt 30 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE DUMP_FIXTURES NET_FIXTURES EXP1760_ARGUMENTS [--ranges]' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); n=$(realpath "$4")
l=$(realpath "$5"); ranges=$(realpath "$6")
mixed=$(realpath "${15}"); shared=$(realpath "${17}"); surface=$(realpath "${19}"); children=$(realpath "${24}")
(cd "$l" && sha256sum -c "$here/inputs.sha256" >/dev/null)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for group in '1670 geometry' '1681 topology' '1685 syntax' '1687 attribute'; do
    read -r id name <<< "$group"
    xz -dc "$l/EXP$id/proof.json.xz" >"$tmp/$name.json"
done
xz -dc "$l/EXP1681/current-scope.json.xz" >"$tmp/scope.json"
python3 -B "$l/EXP1687/inject.py" "$l/EXP1685/check.cjs" "$l/EXP1684/check.cjs" "$tmp/attr.cjs" "$tmp/body.cjs"
python3 -B "$l/EXP1691/inject.py" "$tmp/body.cjs" "$l/EXP1691/inspect.jsinc" >"$tmp/carrier.cjs"
python3 -B "$here/inject.py" "$tmp/carrier.cjs" "$here/inspect.jsinc" "$l" "$surface" "$children" "$mixed" "$shared" >"$tmp/check.cjs"
node "$tmp/check.cjs" "$r" "$s" "$f" "$tmp/scope.json" "$tmp/geometry.json" "$ranges/geometry.ndjson"  "$tmp/topology.json" "$ranges/topology.ndjson" "$tmp/syntax.json" "$ranges/syntax.ndjson"  "$tmp/attribute.json" "$ranges/attributes.ndjson" >"$tmp/raw.json"
python3 -B "$here/make_delta.py" "$l" "$tmp/raw.json" "$tmp/delta.json" | cmp - <(xz -dc "$here/proof.json.xz")
bash "$here/replay-net.sh" "$r" "$s" "$n" "$l" | cmp - "$here/net-proof.json"
python3 -B "$here/audit.py" "$here/proof.json.xz" "$tmp/delta.json" "${@:5:25}" | cmp - "$here/union.json"
if [ "${30:-}" = --ranges ]; then cat "$tmp/delta.json"; fi
