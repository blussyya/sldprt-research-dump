#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
R="$W/reader-7fc7a2e"
python -B - "$S" <<'PY' >"$T/originals.json"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1]+'/EXP186/atlas.json.xz')))])))
PY
node "$S/EXP1586/read_original.cjs" "$R" "$W/research" "$S/EXP2013/scope.json" |
    python -B "$D/check.py" "$S" original | cmp - "$D/original.json"
sed 's/|Definition//g' "$S/EXP2013/read.cjs" >"$T/net.cjs"
node "$T/net.cjs" "$R" "$W/net-source/parts" "$T/originals.json" net |
    python -B "$D/check.py" "$S" net | cmp - <(xz -dc "$D/net.json.xz")
python -B "$D/atlas.py" "$S" "$D/original.json" | cmp - "$D/atlas.json"
