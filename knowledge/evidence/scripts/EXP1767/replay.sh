#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE ORIGINAL_FIXTURES NET_FIXTURES LATER_EVIDENCE' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$5")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames.json"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$d/inspect-original.inc" original > "$t/original.cjs"
node "$t/original.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frames.json" | cmp - <(xz -dc "$d/original-proof.json.xz")
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect-net.inc" net "$d/net-tail.inc" > "$t/net.cjs"
node "$t/net.cjs" "$r" "$s" "$4" "$t/roster.json" 2>"$t/net-census.json" | cmp - <(xz -dc "$d/net-proof.json.xz")
cmp "$t/net-census.json" "$d/net-census.json"
