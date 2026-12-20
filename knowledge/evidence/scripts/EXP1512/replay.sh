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
for f in all-45 repeat-65 reverse-45; do
    xz -dc "$here/$f.ndjson.xz" >"$tmp/$f.ndjson"
done
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" | cmp - "$tmp/all-45.ndjson"
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" --digits 65 --only 7336 --only 12992 --only 805 | cmp - "$tmp/repeat-65.ndjson"
python3 -B "$here/run_batch.py" "$tmp/inputs.ndjson" --jobs "$j" --only 12992 --only 13007 --flip-edge-sense | cmp - "$tmp/reverse-45.ndjson"
python3 -B "$here/audit.py" "$tmp"
