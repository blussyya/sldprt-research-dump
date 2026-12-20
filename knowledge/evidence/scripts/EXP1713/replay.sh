#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT EXP1670_SCOPE_JSON EXP1688_PROOF_JSON' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
node "$here/read.cjs" "$@" | python3 -B "$here/audit.py"
