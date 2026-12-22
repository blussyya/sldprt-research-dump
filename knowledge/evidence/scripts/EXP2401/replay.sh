#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; e=${2:-"$s/EXP2389"}; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
{
  python3 -B "$s/EXP2271/make.py" "$s"
  python3 -B "$d/inject.py" "$e/read.inc" "$d/incident.inc"
  sed -n '/^const out=\[\];$/,$p' "$s/EXP2271/finish.inc"
} >"$t/read.cjs"
jq '[.rows[]|select(.finiteCellArc.verdict=="simple arc through one radical join")|.h]|unique' "$e/net.json" >"$t/wanted"
xz -dc "$s/EXP1448/checked.json.xz" |
  jq --slurpfile w "$t/wanted" '{rows:[.rows[]|select(.h as $p|$w[0]|index($p))]}' >"$t/scope"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/scope" |
  python3 -B "$d/check.py" "$s" "$e" "${3:-"$s/EXP2397"}"
