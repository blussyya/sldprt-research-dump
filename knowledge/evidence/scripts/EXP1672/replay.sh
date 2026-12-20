#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
{
 cat "$s/EXP1460/native-input.cjs" "$here/read.cjs"
} | node - "$@" "$here/scope.json" | cmp - <(xz -dc "$here/inventory.json.xz")
{
 cat "$s/EXP1460/native-input.cjs"
 python3 -B "$s/EXP1572/inject.py" "$s/EXP1516/census.cjs" "$s/EXP1572/simple.cjs" |
   sed -e '/const wrong=A.findIndex/a if(wrong<0)return "no alternate loop";' -e '/^const out=\[/,$d'
 cat "$here/plane.cjs"
} | node - "$@" <(xz -dc "$s/EXP1448/checked.json.xz") | cmp - "$here/plane.json"
