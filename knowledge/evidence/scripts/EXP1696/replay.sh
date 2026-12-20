#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS VERIFIED_RANGE_DIRECTORY EXP1688_RESIDUAL_NDJSON' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
r=$(realpath "$2")
original=$(realpath "$3")
common=(
  --index attributes "$s/EXP1687/proof.json.xz" "$r/attributes.ndjson"
  --index precision "$s/EXP1690/proof.json.xz" "$r/precision.ndjson"
  --index carriers "$s/EXP1691/proof.json.xz" "$r/carriers.ndjson"
  --index genericAttributes "$s/EXP1694/proof.json.xz" "$r/generic-attributes.ndjson"
  --chart "$s/EXP1689/proof.json.xz" "$s/EXP1689/overlay.json")
python3 -B "$s/EXP1693/union.py" "$s/EXP1681/current-scope.json.xz" "$s/EXP1670/proof.json.xz" \
  --index geometry "$s/EXP1670/proof.json.xz" "$r/geometry.ndjson" \
  --index topology "$s/EXP1681/proof.json.xz" "$r/topology.ndjson" \
  --index syntax "$s/EXP1685/proof.json.xz" "$r/syntax.ndjson" "${common[@]}" |
  cmp - "$e/union-proof.json"
PYTHONPATH="$s/EXP1693" python3 -B "$e/project_residual.py" "$s/EXP1688/proof.json.xz" "$original" \
  "$s/EXP1670/proof.json.xz" "${common[@]}" |
  cmp - "$e/residual-proof.json"
