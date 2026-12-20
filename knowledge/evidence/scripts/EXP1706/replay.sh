#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT EXP1670_SCOPE_JSON EXP1688_PROOF_JSON EXP1699_DIR' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
node "$here/read.cjs" "${@:1:5}" | python3 -B "$here/audit.py" "$2" "$6/audit.py"
