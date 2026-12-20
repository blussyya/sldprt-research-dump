#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3
node "$here/check.cjs" "$r" "$s" "$o" | cmp - "$here/proof.json"
python3 -B "$here/physical.py" "$s" "$o" "$here/proof.json" | cmp - "$here/physical.json"
