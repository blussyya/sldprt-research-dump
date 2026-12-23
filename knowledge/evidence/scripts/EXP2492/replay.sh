#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP2412/proof.json.xz" > "$t/want"
echo "ab26a7342e8a66d01c5e8385efb2db53cecc414751de0b94ab3e814d48309b56  $t/want" | sha256sum -c - >/dev/null
xz -dc "$s/EXP1448/checked.json.xz" > "$t/scope"
python3 -B "$d/build.py" "$s" "$d" > "$t/read.cjs"
WITNESS="$t/want" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
python3 -B "$d/check.py"
