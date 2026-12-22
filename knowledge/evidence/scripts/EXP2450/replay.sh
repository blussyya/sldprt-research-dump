#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
source="$s/EXP2444/proof.json"; if (( $# > 1 )); then source="$2"; fi
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$d/build.py" "$s" "$d" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
python3 -B "$d/check.py" "$s" "$source"
