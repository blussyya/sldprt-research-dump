#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); mode=original
s="$w/research/knowledge/evidence/scripts"; source="$s/EXP1980"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$source/scope.py" "$s" "$mode" > "$t/scope.json"
python3 -B "$source/extend.py" "$s" "$mode" "$source/extract.inc" > "$t/inspect.inc"
  export RESIDUAL="$t/residual.ndjson" RESIDUAL_SHA=00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  xz -dc "$s/EXP1969/residual.ndjson.xz" > "$RESIDUAL"
  xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect.inc" original |
       sed 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' > "$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" |
       python3 -B "$d/check.py" "$s"
