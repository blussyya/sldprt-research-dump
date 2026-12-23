#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
R=$(realpath "$1")
INPUT=$(realpath "$2")
MODE=$3
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
if [ "$MODE" = original ]; then
  python3 -B "$D/scope.py" "$S" > "$T/scope.json"
elif [ "$MODE" = net ]; then
  printf '{"rows":[]}' > "$T/scope.json"
else
  exit 2
fi
node "$S/EXP1990/read-rf.cjs" "$R" "$INPUT" "$T/scope.json" "$MODE" | python3 -B "$D/check.py" "$MODE" "$T/scope.json" > "$T/result.json"
cmp "$D/$MODE.json" "$T/result.json"
