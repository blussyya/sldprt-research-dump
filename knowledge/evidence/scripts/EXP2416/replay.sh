#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
if [[ $# == 2 ]]; then
  prior=$2
else
  prior="$t/precision"
  xz -dc "$s/EXP2412/proof.json.xz" > "$prior"
fi
echo "ab26a7342e8a66d01c5e8385efb2db53cecc414751de0b94ab3e814d48309b56  $prior" | sha256sum -c - >/dev/null
jq '[.[]| .witness=[.witness[]?|select(.kind=="VERTEX" and .cmp=="equal" and .nativeWord[2]==.bodyWord[2])]|select(.witness|length>0)]' "$prior" > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' > "$t/scope"
python3 -B "$d/inject.py" "$s" > "$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope"
