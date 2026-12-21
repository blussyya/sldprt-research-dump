#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$d/inject.py" "$d/check.inc" "$s/EXP1758/check.cjs"; } > "$t/check.cjs"
ONE=<(xz -dc "$s/EXP1658/inventory.json.xz") MANY=<(xz -dc "$s/EXP1672/inventory.json.xz") \
  node "$t/check.cjs" "$1" "$s" "$3" "$4" <(xz -dc "$s/EXP1448/checked.json.xz") |
  cmp - <(xz -dc "$d/proof.json.xz")

