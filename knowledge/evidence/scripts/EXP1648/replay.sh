#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
   echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
   exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$(cd "$2" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python -B "$here/rank_scope.py" "$s/EXP1645" "$s/EXP1641" > "$tmp/original-scope.json"
python -B "$here/scout.py" "$s" "$3" "$tmp/original-scope.json" | cmp - <(xz -dc "$here/original.json.xz")
node "$here/read_net.cjs" "$1" "$4" "$s/EXP1448/original-parts.json" |
    python -B "$here/detail_net.py" "$s" | cmp - <(xz -dc "$here/net.json.xz")
