#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1688/proof.json.xz" > "$t/pin"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/pin" |
python3 -B "$d/compact.py"
