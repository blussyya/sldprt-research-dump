#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1672_PLANE_JSON' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
prior=$(realpath "$5")
{
 cat "$s/EXP1460/native-input.cjs"
 python3 -B "$s/EXP1572/inject.py" "$s/EXP1516/census.cjs" "$s/EXP1572/simple.cjs" |
   sed -e '/const wrong=A.findIndex/a if(wrong<0)return "no alternate loop";' -e '/^const out=\[/,$d'
 cat "$here/check.cjs"
} | OLD="$prior" node - "${@:1:4}" <(xz -dc "$s/EXP1448/checked.json.xz")
