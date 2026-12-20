#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$(cd "$2" && pwd)
bash "$here/replay-evidence.sh" "$@" | cmp - <(xz -dc "$here/proof.json.xz")
python -B "$here/make_delta.py" "$here/proof.json.xz" | cmp - <(xz -dc "$here/delta.json.xz")
python -B "$s/EXP1641/check_audit_merge.py" "$s/EXP1645" | cmp - <(cat "$here"/full-audit.part??.xz | xz -dc)
