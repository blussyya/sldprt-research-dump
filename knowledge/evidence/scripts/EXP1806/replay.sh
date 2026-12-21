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
xz -dc "$s/EXP1670/scope.json.xz" > "$t/orig-scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/orig-frames"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/net-roster"
python3 -B "$s/EXP1744/inject.py" "$s/EXP1709/read.cjs" > "$t/read-original.cjs"
node "$t/read-original.cjs" "$1" "$s" "$3" "$t/orig-scope" "$t/orig-frames" |
  python3 -B "$d/check.py" "$s" > "$t/strict-original.json" &
a=$!
node "$s/EXP1744/read-net.cjs" "$1" "$s" "$4" "$t/net-roster" 2> "$t/strict-net-census.json" |
  python3 -B "$d/check.py" "$s" > "$t/strict-net.json" &
b=$!
wait "$a"; wait "$b"
cmp "$t/strict-net-census.json" "$s/EXP1744/net-census.json"
python3 -B "$d/align.py" "$t/strict-original.json" "$t/strict-net.json" "$t/strict-net-census.json" "$s" "$t/delta.json" | cmp - "$d/summary.json"
cmp "$t/delta.json" <(xz -dc "$d/delta.json.xz")
for p in original net; do cmp "$t/strict-$p.json" <(xz -dc "$d/$p.json.xz"); done

