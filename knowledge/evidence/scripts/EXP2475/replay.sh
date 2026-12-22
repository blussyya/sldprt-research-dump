#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
b="${2:-$s/EXP2470/proof.json.xz}"
python3 -B "$d/scope.py" "$s" "$b" > "$t/samples"
xz -dc "$s/EXP2451/proof.json.xz" >"$t/domains"
jq '[.[]|{h,group,code,cfg,stream,expandedDigest}]' "$t/samples" >"$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' >"$t/scope"
python3 -B "$d/inject.py" "$s" >"$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
python3 -B "$d/check.py" "$s" "$t/domains" "$t/samples"
