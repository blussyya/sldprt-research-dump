#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts; route=$s/EXP2356
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
{ xz -dc "$s/EXP2271/original.json.xz"; xz -dc "$s/EXP2271/net.json.xz"; } |
   jq -cs '[.[][]|select(.h|test("^(f750218b|d472197d|5a8321d3)"))]' > "$t/pin"
xz -dc "$s/EXP2048/census.json.xz" | jq -c '.rows[]|select(.h|startswith("f750218b"))' > "$t/local"
{ cat "$s/EXP1460/native-input.cjs" "$route/inspect.inc" "$route/read.inc"; } |
  PINS="$t/pin" LOCALPIN="$t/local" node - "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
  python3 -B "$d/check.py" "$route"
