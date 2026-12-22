#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
prior=${2:-"$s/EXP2412/proof.json.xz"}
scope=${3:-"$s/EXP2451/proof.json.xz"}
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
if [[ "$prior" == *.xz ]]; then xz -dc "$prior" > "$t/prior"; else cp "$prior" "$t/prior"; fi
echo "ab26a7342e8a66d01c5e8385efb2db53cecc414751de0b94ab3e814d48309b56  $t/prior" | sha256sum -c - >/dev/null
if [[ "$scope" == *.xz ]]; then xz -dc "$scope" > "$t/domains"; else cp "$scope" "$t/domains"; fi
echo "adaef4fcc9d61b05b6cd228fa6f071c05805782f5df69306472d2c6a162807b9  $t/domains" | sha256sum -c - >/dev/null
hold_source=${4:-"$s/EXP2458/proof.json.xz"}
hold="$t/hold"
if [[ "$hold_source" == *.xz ]]; then xz -dc "$hold_source" > "$hold"; else cp "$hold_source" "$hold"; fi
echo "3f9bf75e2e61cef07211a5372deb61a586279d7d8728b6a9c15477e88964c617  $hold" | sha256sum -c - >/dev/null
alias="$s/EXP2450/proof.json"
echo "f9a8aac4dd605ad12b46487992bba66ddf75753d6595ea4d96830d860ee5f24c  $alias" | sha256sum -c - >/dev/null
jq '[.rows[]|select(.state=="literal unit frame or radius withheld" or .state=="different saved host identity held out")|.h]|unique' "$hold" > "$t/targets"
jq -c --slurpfile w "$t/targets" '[.[]|select(.h as $h|$w[0]|index($h))| {h,group,code,cfg,stream,expandedDigest}]' "$t/prior" > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' > "$t/scope"
python3 -B "$d/inject.py" "$s" > "$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" | python3 -B "$d/check.py" "$t/domains" "$s" "$hold" "$alias"
