#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
node "$here/check_legacy_root_scope.cjs" "$1" "$3" | cmp - "$here/legacy-root-scope-proof.json"
python -B "$here/propose_legacy_root_scope.py" "$s/EXP1630" "$here/legacy-root-scope-proof.json" | cmp - "$here/legacy-root-scope-proposed.json"
python -B "$here/coverage.py" | cmp - <(cat "$here"/full-audit.part*.xz | xz -dc)
