#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
bash "$here/replay-evidence.sh" "$@" | cmp - <(xz -dc "$here/proof.json.xz")
python3 -B -c 'import json,lzma,sys; print(json.dumps(json.load(lzma.open(sys.argv[1]))["delta"],separators=(",",":")))' "$here/proof.json.xz" |
    cmp - <(xz -dc "$here/delta.json.xz")
python3 -B "$s/EXP1641/check_audit_merge.py" "$s/EXP1655" | cmp - <(cat "$here"/full-audit.part??.xz | xz -dc)
