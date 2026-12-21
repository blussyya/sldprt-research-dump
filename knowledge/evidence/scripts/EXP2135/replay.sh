#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
xz -dc "$D/scope.json.xz" >"$T/scope.json"
python -B - "$S" <<'PY' >"$T/originals.json"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1]+'/EXP186/atlas.json.xz')))])))
PY
node "$S/EXP2013/read.cjs" "$R" "$W/research" "$T/scope.json" original |
    python -B "$D/check.py" "$S" original "$D/scope.json.xz" | cmp - <(xz -dc "$D/original.json.xz")
node "$S/EXP2013/read.cjs" "$R" "$W/net-source/parts" "$T/originals.json" net |
    python -B "$D/check.py" "$S" net "$D/scope.json.xz" | cmp - <(xz -dc "$D/net.json.xz")
python -B "$D/atlas.py" "$S" "$D/scope.json.xz" | cmp - "$D/atlas.json"
