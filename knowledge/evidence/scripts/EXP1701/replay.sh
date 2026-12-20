#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT EXP1670_SCOPE_JSON EXP1688_PROOF_JSON EXP1699_DIR' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
node "$6/read.cjs" "${@:1:5}" | python3 -B "$here/audit.py" "$6/audit.py" "$6/proof.json.xz"
