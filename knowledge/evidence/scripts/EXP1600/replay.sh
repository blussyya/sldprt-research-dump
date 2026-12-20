#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s"/EXP1522/proof.part*.xz | xz -dc >"$tmp/cylinders.json"
xz -dc "$s/EXP1597/proof.json.xz" >"$tmp/spheres.json"
export CYLS=$tmp/cylinders.json SPHS=$tmp/spheres.json
cat "$s/EXP1460/native-input.cjs" "$here/read.cjs" |
 node - "$@" "$tmp/membership.json" | cmp - "$here/proof.json"
