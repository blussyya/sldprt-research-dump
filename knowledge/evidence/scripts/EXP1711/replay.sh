#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1680_PROOF_JSON' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
{ cat "$2/EXP1460/native-input.cjs" "$here/check.cjs"; } |
  PRIOR="$5" node - "${@:1:4}" <(xz -dc "$2/EXP1448/checked.json.xz")
