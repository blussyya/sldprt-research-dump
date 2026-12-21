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
exp=${EXP1776_DIR:-$p/EXP1776}
xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames.json"
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
python3 -B "$d/inject_parents.py" "$exp/inspect.inc" > "$t/inspect.inc"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect.inc" original > "$t/original.cjs"
python3 -B "$exp/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/net-tail.inc"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect.inc" net "$t/net-tail.inc" > "$t/net.cjs"
{ node "$t/original.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frames.json";
  node "$t/net.cjs" "$r" "$s" "$4" "$t/roster.json"; } |
  python3 -B "$d/extract.py" "$exp/proof.ndjson.xz"
