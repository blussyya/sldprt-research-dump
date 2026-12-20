#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$s/EXP1627/proof.json.xz" >"$tmp/spun.json"
export SPUN="$tmp/spun.json"
for digits in 80 110;do
 cat "$s/EXP1460/native-input.cjs" "$here/read.cjs" |
  node - "$@" "$tmp/membership.json" |
  python3 -B "$here/check.py" "$digits" | cmp - "$here/proof.json"
done
