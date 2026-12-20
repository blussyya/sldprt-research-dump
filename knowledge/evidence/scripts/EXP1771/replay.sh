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
xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames.json"
xz -dc "$p/EXP1689/proof.json.xz" >"$t/charts.json"
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
python3 -B "$d/inject.py" "$p/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/original.cjs"
E1448="$t/roster.json" E1689="$t/charts.json" node "$t/original.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frames.json"
python3 -B "$d/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect.inc" net "$p/EXP1759/net-tail.inc" >"$t/net.cjs"
E1448="$t/roster.json" node "$t/net.cjs" "$r" "$s" "$4" "$t/roster.json"
