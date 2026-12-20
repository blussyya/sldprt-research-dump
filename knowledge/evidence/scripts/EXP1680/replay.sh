#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1677_CHECK_CJS EXP1672_INVENTORY_XZ' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
{
 cat "$s/EXP1460/native-input.cjs"
 sed '/^const scope=/,$d' "$5"
 cat "$here/check.cjs"
} | INVENTORY=<(xz -dc "$6") node - "${@:1:4}" <(xz -dc "$s/EXP1448/checked.json.xz")
