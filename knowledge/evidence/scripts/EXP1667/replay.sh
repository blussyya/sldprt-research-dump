#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
bash "$e/replay-evidence.sh" "$@" | cmp - <(cat "$e"/proof.part??.xz | xz -dc)
cat "$e"/proof.part??.xz | xz -dc |
    python3 -B -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["delta"],separators=(",",":")))' |
    cmp - <(xz -dc "$e/delta.json.xz")
python3 -B "$s/EXP1641/check_audit_merge.py" "$s/EXP1667" | cmp - <(cat "$e"/full-audit.part??.xz | xz -dc)
