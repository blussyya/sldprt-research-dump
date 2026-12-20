#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE DUMP_FIXTURES NET_FIXTURES LATER_EVIDENCE' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$5")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" >"$t/frames.json"
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster.json"
python3 -B "$d/inject.py" "$p/EXP1730/read.cjs" original >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frames.json" |
    python3 -B "$d/check.py" "$p/EXP1715/certify.py" "${DIGITS:-80}"
python3 -B "$d/inject.py" "$p/EXP1744/read-net.cjs" net >"$t/net.cjs"
node "$t/net.cjs" "$r" "$s" "$4" "$t/roster.json" |
    python3 -B "$d/check.py" "$p/EXP1715/certify.py" "${DIGITS:-80}"
