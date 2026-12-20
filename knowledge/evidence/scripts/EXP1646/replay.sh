#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$tmp/membership.json"
cat "$s/EXP1460/native-input.cjs" "$here/read-sign.cjs" |
  node - "$@" "$tmp/membership.json" |
  python3 -B "$here/check-sign.py" "$s/EXP1642/check.py" |
  cmp - "$here/proof-sign.json"
cat "$s"/EXP1529/proof.part*.xz | xz -dc |
  python3 -B "$here/count-band-controls.py" | cmp - "$here/proof-bands.json"
