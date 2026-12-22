#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
prior=${2:-"$s/EXP2412/proof.json.xz"}
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
if [[ "$prior" == *.xz ]]; then xz -dc "$prior" > "$t/prior"; else cp "$prior" "$t/prior"; fi
echo "ab26a7342e8a66d01c5e8385efb2db53cecc414751de0b94ab3e814d48309b56  $t/prior" | sha256sum -c - >/dev/null
jq -c '[.[]| {h,group,code,cfg,stream,expandedDigest}]' "$t/prior" > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' > "$t/scope"
python3 -B "$d/inject.py" "$s" > "$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope"
