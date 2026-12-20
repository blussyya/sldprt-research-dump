#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
node "$here/read.cjs" "$@" "$tmp/membership.json" >"$tmp/native.ndjson"
python3 -B "$here/check.py" "$s/EXP1485/verify.py" "$tmp/native.ndjson" | cmp - "$here/single.json"
python3 -B "$here/check_multi.py" "$s/EXP1485/verify.py" "$tmp/native.ndjson" | cmp - "$here/multi.json"
