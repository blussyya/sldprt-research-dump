#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
if [ "$3" = original ]; then
  python3 -B "$S/EXP2521/rank_cmgr.py" "$S" scope > "$T/scope.json"
elif [ "$3" = net ]; then
  printf '{"rows":[]}' > "$T/scope.json"
else
  exit 2
fi
node "$D/read.cjs" "$1" "$2" "$T/scope.json" "$3" | python3 -B "$D/check.py" "$S" "$3" "$T/scope.json" > "$T/res.json"
cmp "$T/res.json" <(xz -dc "$D/$3.json.xz")
