#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); d=$(cd "$(dirname "$0")"&&pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
b="$s/EXP2470/proof.json.xz"; if (( $# > 1 )); then b="$2"; fi
xz -dc "$b" >"$t/new"
xz -dc "$s/EXP2412/proof.json.xz" >"$t/old"
xz -dc "$s/EXP2451/proof.json.xz" >"$t/domains"
jq '[.rows[]|select(.group=="net" and .state=="compared")|.h]|unique' "$t/new" >"$t/targets"
jq -c --slurpfile ids "$t/targets" '[.[]|select(.h as $h|$ids[0]|index($h))|{h,group,code,cfg,stream,expandedDigest}]' "$t/old" >"$t/want"
xz -dc "$s/EXP1448/checked.json.xz" | jq --slurpfile p "$t/want" '{rows:[.rows[]|select(.h as $h|$p[0]|any(.h==$h))]}' >"$t/scope"
python3 -B "$d/inject.py" "$s" >"$t/probe"
WITNESS="$t/want" node "$t/probe" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
python3 -B "$d/check.py" "$s" "$t/domains" "$t/new"
