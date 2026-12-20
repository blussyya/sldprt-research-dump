#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 4 ] || [ "$#" -gt 5 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "${5:-$2}")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" >"$t/scope.json"
xz -dc "$p/EXP1688/proof.json.xz" >"$t/frame-proof.json"
xz -dc "$s/EXP1448/checked.json.xz" >"$t/members.json"
node "$d/read.cjs" "$r" "$s" "$3" "$t/scope.json" "$t/frame-proof.json" | cmp - <(xz -dc "$d/original-proof.json.xz")
node "$d/read-net.cjs" "$r" "$s" "$4" "$t/members.json" | cmp - <(xz -dc "$d/net-proof.json.xz")
python3 -B "$d/propose.py" "$d/original-proof.json.xz" "$p/EXP1688/proof.json.xz" |
    sha256sum | cut -d' ' -f1 | cmp - "$d/delta.sha256"
