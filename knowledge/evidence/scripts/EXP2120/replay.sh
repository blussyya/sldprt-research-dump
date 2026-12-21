#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
node "$S/EXP1586/read_original.cjs" "$R" "$W/research" "$S/EXP2046/scope.json" |
    python3 -B "$D/check.py" "$S" original | cmp - "$D/original.json"
sed 's/|Definition//g' "$S/EXP2013/read.cjs" >"$T/net-reader.cjs"
python3 -B - "$S/EXP186/atlas.json.xz" <<'PY' >"$T/original-ids.json"
import json,lzma,sys
print(json.dumps({'rows':[[h]for h in sorted(json.load(lzma.open(sys.argv[1])))]},separators=(',',':')))
PY
node "$T/net-reader.cjs" "$R" "$W/net-source/parts" "$T/original-ids.json" net |
    python3 -B "$D/check.py" "$S" net | cmp - "$D/net.json"
python3 -B "$D/propose.py" "$S" "$D" | cmp - "$D/delta.json"
