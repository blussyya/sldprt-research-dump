#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
bash "$e/replay-evidence.sh" "$@" | cmp - <(xz -dc "$e/proof.json.xz")
python3 -B "$s/EXP1641/check_audit_merge.py" "$s/EXP1669" | cmp - <(cat "$e"/full-audit.part??.xz | xz -dc)
