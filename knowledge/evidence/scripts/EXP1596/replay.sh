#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s/EXP1460/native-input.cjs" "$here/check.cjs" |
    node - "$@" "$tmp/membership.json" >"$tmp/report.json"
cat "$here"/proof.part??.xz | xz -dc | cmp - "$tmp/report.json"
python3 -B "$here/summarize.py" <"$tmp/report.json" | cmp - "$here/summary.json"
export CHECK_DECIMAL=1
cat "$s/EXP1460/native-input.cjs" "$here/check.cjs" |
    node - "$@" "$tmp/membership.json" |
    python3 -B "$here/python_roundtrip.py" | cmp - "$here/python-summary.json"
