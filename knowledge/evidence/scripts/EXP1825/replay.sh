#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
prior="$s/EXP1791"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$prior/inputs.sha256" >/dev/null)
python3 -B "$d/extend.py" "$prior/peer.inc" "$d/dummy.inc" > "$t/peer.inc"
python3 -B "$prior/inject.py" "$s/EXP1788/check.inc" "$t/peer.inc" > "$t/combined.inc"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$s/EXP1788/inject.py" "$t/combined.inc" "$s/EXP1758/check.cjs"; } > "$t/read.cjs"
ONE=<(xz -dc "$s/EXP1658/inventory.json.xz") MANY=<(xz -dc "$s/EXP1672/inventory.json.xz") \
  node "$t/read.cjs" "$1" "$s" "$3" "$4" <(xz -dc "$s/EXP1448/checked.json.xz") |
  python3 -B "$d/report.py" "$prior" "$s"

