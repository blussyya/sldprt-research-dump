#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 2 ]; then
    echo 'usage: replay.sh EVIDENCE_SCRIPTS VERIFIED_RANGE_DIRECTORY' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$1")
r=$(realpath "$2")
python3 -B "$e/union.py" "$s/EXP1681/current-scope.json.xz" "$s/EXP1670/proof.json.xz" \
  --index geometry "$s/EXP1670/proof.json.xz" "$r/geometry.ndjson" \
  --index topology "$s/EXP1681/proof.json.xz" "$r/topology.ndjson" \
  --index syntax "$s/EXP1685/proof.json.xz" "$r/syntax.ndjson" \
  --index attributes "$s/EXP1687/proof.json.xz" "$r/attributes.ndjson" \
  --index precision "$s/EXP1690/proof.json.xz" "$r/precision.ndjson" \
  --index carriers "$s/EXP1691/proof.json.xz" "$r/carriers.ndjson" \
  --chart "$s/EXP1689/proof.json.xz" "$s/EXP1689/overlay.json" |
  cmp - "$e/proof.json"
