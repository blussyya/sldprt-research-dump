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
coverage=${4:-"$s/EXP2470/proof.json.xz"}
if [[ "$coverage" == *.xz ]]; then xz -dc "$coverage" > "$t/coverage"; else cp "$coverage" "$t/coverage"; fi
echo "3c4efa65dff708e2948e6d8ce652af6fcd5676fb7e3186c44af0202ac38bc848  $t/coverage" | sha256sum -c - >/dev/null
python3 -B "$d/check.py" "$t/coverage" > "$t/targets"
jq -c --slurpfile w "$t/targets" '[.[]|select(.h as $h|$w[0]|index($h))| {h,group,code,cfg,stream,expandedDigest}]' "$t/prior" > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' > "$t/scope"
python3 -B "$d/inject.py" "$s" > "$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" | python3 -B "$d/check.py" "$t/coverage" "$t/domains"
