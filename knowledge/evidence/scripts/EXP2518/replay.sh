#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
python3 -B "$D/scope.py" "$S" "$3" > "$T/scope.json"
node "$S/EXP1593/read_config_drafting.cjs" "$1" "$2" "$T/scope.json" | python3 -B "$D/check.py" "$S" "$T/scope.json" > "$T/res.json"
cmp "$T/res.json" <(xz -dc "$D/$3.json.xz")
