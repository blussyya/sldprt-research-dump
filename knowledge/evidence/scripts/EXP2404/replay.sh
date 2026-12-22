#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; e=${2:-"$s/EXP2389"}; f=${3:-"$s/EXP2403"}; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
{
  python3 -B "$s/EXP2271/make.py" "$s"
  python3 -B "$d/inject.py" "$e/read.inc"
  sed -n '/^const out=\[\];$/,$p' "$s/EXP2271/finish.inc"
} >"$t/read.cjs"
xz -dc "$s/EXP1448/checked.json.xz" | jq '{rows:[.rows[]|select(.h|startswith("3fdc05bd"))]}' >"$t/scope"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/scope" |
  python3 -B "$d/check.py" "$s" "$e" "$f"
