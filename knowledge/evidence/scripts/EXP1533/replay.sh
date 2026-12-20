#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
 echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
 exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
 node "$s/EXP1518/read.cjs" "$r" "$o"
 node "$s/EXP1518/read.cjs" "$r" "$n"
} >"$tmp/input.ndjson"
p=$s/EXP1524
python3 -B "$here/check.py" "$p/original.json" "$p/net.json" <"$tmp/input.ndjson" | cmp - "$here/proof.json"
node "$here/check_reader.cjs" "$r" "$p/original.json" "$p/net.json" <"$tmp/input.ndjson" | cmp - "$here/reference-reader.json"
