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
xz -dc "$s/EXP1477/finite.ndjson.xz" >"$tmp/prior.ndjson"
{ cat "$s/EXP1460/native-input.cjs" "$here/extract.cjs"; } |
    OFFSET_PRIOR="$tmp/prior.ndjson" node - "$@" "$tmp/membership.json" >"$tmp/inputs.ndjson"
j=${JOBS:-6}
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" | cmp - "$here/all-wide-45.ndjson"
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" --digits 65 | cmp - "$here/all-wide-65.ndjson"
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" --only 373 --only 378 --only 10898 --flip-offset | cmp - "$here/opposite-45.ndjson"
python3 -B "$here/audit.py" "$here"
