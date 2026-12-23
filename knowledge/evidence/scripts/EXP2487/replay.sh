#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
b="${2:-$s/EXP2475/proof.json}"
echo "ae03cec4ad12f3e78c546704a222bfd6a83de44b31efa080215a6f3bd626d859  $b" | sha256sum -c - >/dev/null
xz -dc "$s/EXP2412/proof.json.xz" | jq --slurpfile b "$b" '[.[]|select(.h as $h|$b[0]|any(.h==$h and (.edge==6321 or .edge==20805)))|{h,group,code,cfg,stream,expandedDigest}]' > "$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' >"$t/scope"
python3 -B "$d/inject.py" "$s" >"$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
python3 -B "$d/check.py" "$s" "$b"
