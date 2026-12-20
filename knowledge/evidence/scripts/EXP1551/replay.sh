#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$tmp/membership.json"
{ cat "$s/EXP1460/native-input.cjs" "$s/EXP1547/read.cjs"; } |
    node - "$r" "$s" "$o" "$n" "$tmp/membership.json" > "$tmp/native.json"
xz -dc "$here/proof.json.xz" > "$tmp/proof.json"
for digits in 70 100; do
    python3 -B "$here/check.py" "$tmp/native.json" "$digits" | cmp - "$tmp/proof.json"
done
python3 -B "$here/summary.py" "$tmp/proof.json" | cmp - "$here/summary.json"
