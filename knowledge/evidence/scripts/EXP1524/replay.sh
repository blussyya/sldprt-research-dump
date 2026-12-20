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
node "$s/EXP1518/read.cjs" "$r" "$o" |
 python3 -B "$here/check.py" "$s" original >"$tmp/original.json"
node "$s/EXP1518/read.cjs" "$r" "$n" |
 python3 -B "$here/check.py" "$s" net >"$tmp/net.json"
cmp "$tmp/original.json" "$here/original.json"
cmp "$tmp/net.json" "$here/net.json"
python3 -B "$here/propose.py" "$s" "$o" "$tmp"
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
