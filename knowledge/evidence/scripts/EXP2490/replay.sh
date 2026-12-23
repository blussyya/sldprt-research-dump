#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
prior=${2:-"$s/EXP2412/proof.json.xz"}
scope=${3:-"$s/EXP2451/proof.json.xz"}
geom_source=${4:-"$s/EXP2457/proof.json.xz"}
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
if [[ "$geom_source" == *.xz ]]; then
  xz -dc "$geom_source" > "$t/geom"
else
  cp "$geom_source" "$t/geom"
fi
geom="$t/geom"
echo "730d005e57bef477aae74bb7a71249f6af23f05f6500ff9a42fab514840cd768  $geom" | sha256sum -c - >/dev/null
if [[ "$prior" == *.xz ]]; then xz -dc "$prior" > "$t/prior"; else cp "$prior" "$t/prior"; fi
echo "ab26a7342e8a66d01c5e8385efb2db53cecc414751de0b94ab3e814d48309b56  $t/prior" | sha256sum -c - >/dev/null
if [[ "$scope" == *.xz ]]; then xz -dc "$scope" > "$t/domains"; else cp "$scope" "$t/domains"; fi
echo "adaef4fcc9d61b05b6cd228fa6f071c05805782f5df69306472d2c6a162807b9  $t/domains" | sha256sum -c - >/dev/null
jq '[.[]|select(.edges|length>0)|.h]' "$t/domains" > "$t/targets"
jq -c --slurpfile w "$t/targets" '[.[]|select(.h as $h|$w[0]|index($h))| {h,group,code,cfg,stream,expandedDigest}]' "$t/prior" > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' > "$t/scope"
python3 -B "$d/inject.py" "$s" > "$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" | python3 -B "$d/check.py" "$t/domains" "$geom"
