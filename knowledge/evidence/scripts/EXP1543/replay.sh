#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3
python3 -B "$here/census.py" "$s/EXP1539" | cmp - "$here/scope.json"
node "$here/read.cjs" "$r" "$o" "$here/scope.json" |
    python3 -B "$here/check.py" "$s" "$here/scope.json" | cmp - "$here/proof.json"
