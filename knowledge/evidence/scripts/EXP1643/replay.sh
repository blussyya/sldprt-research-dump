#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
node "$here/read_periodic.cjs" "$@" "$here/scope.json" |
    python -B "$here/check_periodic.py" "$2" |
    cmp - "$here/proof.json"
