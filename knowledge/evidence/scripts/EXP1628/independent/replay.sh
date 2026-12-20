#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
node "$s/EXP1456/read-parameters.cjs" "$@" "$s/EXP1454/membership-input.json" >"$tmp/parameters.ndjson"
for digits in 85 110;do
    python3 -B "$here/audit.py" "$tmp/parameters.ndjson" "$digits" | cmp - "$here/proof.json"
done
