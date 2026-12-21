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
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/original.cjs"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$d/inspect.inc" net "$s/EXP1782/net-tail.inc" > "$t/net.cjs"
node "$t/original.cjs" "$1" "$s" "$3" "$t/scope" "$t/frames" > "$t/original.json" &
a=$!
node "$t/net.cjs" "$1" "$s" "$4" "$t/net-roster" > "$t/net.json" 2> "$t/net-census.json" &
b=$!
wait "$a"; wait "$b"
python3 -B "$d/report.py" "$t/original.json" "$t/net.json" "$t/net-census.json" "$s" "$t/delta.json" | cmp - "$d/summary.json"
cmp "$t/delta.json" <(xz -dc "$d/delta.json.xz")

