#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 10 ]; then
    echo 'usage: replay-raw.sh READER BASE_EVIDENCE LATER_EVIDENCE DUMP_FIXTURES RANGE_DIR EXP1719_DELTA EXP1725_DELTA EXP1742_DELTA EXP1759_DELTA EXP1762_DELTA' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); e=$(realpath "$3"); f=$(realpath "$4"); ranges=$(realpath "$5")
(cd "$e" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
for group in '1670 geometry' '1681 topology' '1685 syntax' '1687 attribute'; do
    read -r id name <<< "$group"
    xz -dc "$e/EXP$id/proof.json.xz" > "$t/$name.json"
done
xz -dc "$e/EXP1681/current-scope.json.xz" > "$t/scope.json"
python3 -B "$e/EXP1687/inject.py" "$e/EXP1685/check.cjs" "$e/EXP1684/check.cjs" "$t/attr.cjs" "$t/body.cjs"
python3 -B "$e/EXP1691/inject.py" "$t/body.cjs" "$e/EXP1691/inspect.jsinc" > "$t/carrier.cjs"
python3 -B "$d/inject.py" "$t/carrier.cjs" "$d/inspect.jsinc" "$e" "${@:6}" > "$t/check.cjs"
node "$t/check.cjs" "$r" "$s" "$f" "$t/scope.json" "$t/geometry.json" "$ranges/geometry.ndjson"     "$t/topology.json" "$ranges/topology.ndjson" "$t/syntax.json" "$ranges/syntax.ndjson"     "$t/attribute.json" "$ranges/attributes.ndjson"
