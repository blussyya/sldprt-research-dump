#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 6 ]; then
  echo 'usage: replay.sh EXP1713_DIR READER EVIDENCE_SCRIPTS DUMP_ROOT EXP1670_SCOPE_JSON EXP1688_PROOF_JSON' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
prior=$1
shift
node "$prior/read.cjs" "$@" | python3 -B "$here/check.py" /dev/fd/3 3< <(xz -dc "$prior/proof.json.xz")
