#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
{ cat "$s/EXP1460/native-input.cjs" "$here/census.cjs"; } |
    node - "$@" "$tmp/membership.json" >"$tmp/proof.json"
cat "$here"/proof.part*.xz | xz -dc | cmp - "$tmp/proof.json"
test "$(sha256sum "$tmp/proof.json" | cut -d ' ' -f1)" = "$(cat "$here/proof.sha256")"
cat "$s/EXP1515"/proof.part*.xz | xz -dc >"$tmp/incidence.json"
python3 -B "$here/audit.py" "$tmp/proof.json" "$tmp/incidence.json"
