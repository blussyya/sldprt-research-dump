#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
{
  python3 -B "$s/EXP2271/make.py" "$s"
  cat "$d/read.inc"
  sed -n '/^const out=\[\];$/,$p' "$s/EXP2271/finish.inc"
} >"$t/read.cjs"
if [[ "$mode" == original ]]; then f="$w/research"; else [[ "$mode" == net ]];f="$w/net-source/parts"; fi
xz -dc "$s/EXP1448/checked.json.xz" |
  jq --arg mode "$mode" '{rows:[.rows[]|select(.group==$mode and .sel.selected!=null)]}' >"$t/scope"
python3 -B "$d/check_half.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" |
    python3 -B "$d/check.py" "$s" "$mode"
