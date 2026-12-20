#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/members.json"
node "$d/read.cjs" "$r" "$s" "$t/members.json" "$3" "$4" |
    python3 -B "$d/check.py" "$s" >"$t/proof.json"
cmp "$t/proof.json" <(xz -dc "$d/proof.json.xz")
python3 -B "$d/audit.py" "$s" <"$t/proof.json"
