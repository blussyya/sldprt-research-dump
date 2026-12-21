#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP1790/inject.py" "$s/EXP1788/check.inc" "$s/EXP1790/extract.inc" > "$t/geometry.inc"
sed -e 's/return {geometrySource:inputsToEvaluate(t,basis,pf,pr),aux:si,owner:ptr(t,/return {aux:si,owner:ptr(t,/' "$t/geometry.inc" > "$t/geometry-base.inc"
python3 -B "$s/EXP1792/inject.py" "$t/geometry-base.inc" "$s/EXP1792/analytic.inc" |
    sed -e 's/return {analyticPayload:/return {geometrySource:inputsToEvaluate(t,basis,pf,pr),analyticPayload:/' > "$t/combined.inc"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$s/EXP1788/inject.py" "$t/combined.inc" "$s/EXP1758/check.cjs"; } > "$t/extract.cjs"
ONE=<(xz -dc "$s/EXP1658/inventory.json.xz") MANY=<(xz -dc "$s/EXP1672/inventory.json.xz") \
  node "$t/extract.cjs" "$1" "$s" "$3" "$4" <(xz -dc "$s/EXP1448/checked.json.xz") |
  python3 -B "$d/check.py" "$s" <(xz -dc "$s/EXP1788/proof.json.xz")
