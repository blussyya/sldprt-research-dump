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
cat "$s/EXP1522"/proof.part*.xz >"$tmp/previous.xz"
xz -dc "$tmp/previous.xz" >"$tmp/previous.json"
cat "$here"/proof.part*.xz >"$tmp/proof.xz"
export BASE=$tmp/previous.json
{ cat "$s/EXP1460/native-input.cjs" "$here/census.cjs"; } |
    node - "$@" "$tmp/membership.json" >"$tmp/actual.json"
xz -dc "$tmp/proof.xz" | cmp - "$tmp/actual.json"
test "$(sha256sum "$tmp/actual.json" | cut -d ' ' -f1)" = "$(cat "$here/proof.sha256")"
python3 -B "$here/audit.py" "$tmp/previous.xz" "$tmp/proof.xz" | cmp - "$here/summary.json"
