#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"; prior=${2:-"$s/EXP2364"}; t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
{
  python3 -B "$s/EXP2271/make.py" "$s"
  cat "$d/read.inc"
  sed -n '/^const out=\[\];$/,$p' "$s/EXP2271/finish.inc"
} >"$t/read.cjs"
for mode in original net; do
    if [[ "$mode" == original ]]; then
        h=db8a97e2; f="$w/research"
    else
        h=d9f52d81; f="$w/net-source/parts"
    fi
    xz -dc "$s/EXP1448/checked.json.xz" |
      jq --arg h "$h" '{rows:[.rows[]|select(.h|startswith($h))]}' >"$t/scope"
    MODE=$mode node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" >"$t/$mode"
done
python3 -B "$d/check.py" "$s" "$prior" "$t"
