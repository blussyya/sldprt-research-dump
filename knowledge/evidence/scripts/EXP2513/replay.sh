#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
test "$(git -C "$w/reader-7fc7a2e" rev-parse HEAD)" = 7fc7a2ef7e6567f1b3360a39a019e6d87377764b
(cd "$s" && sha256sum --quiet -c "$d/inputs.sha256")
f="$w/research"
if [[ $2 == net ]]; then f="$w/net-source/parts"; else [[ $2 == original ]]; fi
[[ $3 == probe || $3 == audit ]]
node "$s/EXP2013/read.cjs" "$w/reader-7fc7a2e" "$f" "$s/EXP2099/original-ids.json" "$2" |
 python3 -B "$d/$3.py" "$s" "$2"
