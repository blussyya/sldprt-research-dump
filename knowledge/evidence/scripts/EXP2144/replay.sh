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
sed 's/|Definition//g' "$S/EXP2013/read.cjs" >"$T/net.cjs"
node "$S/EXP1586/read_original.cjs" "$R" "$W/research" "$T/scope.json" |
    python -B "$D/check.py" "$S" original "$D/scope.json.xz" >"$T/original.json" &
A=$!
node "$S/EXP1593/read_config_drafting.cjs" "$R" "$W/research" "$T/scope.json" |
    python -B "$D/check.py" "$S" original "$D/scope.json.xz" >"$T/repeat.json" &
B=$!
node "$T/net.cjs" "$R" "$W/net-source/parts" "$T/originals.json" net |
    python -B "$D/check.py" "$S" net "$D/scope.json.xz" >"$T/net.json" &
C=$!

wait "$A"; wait "$B"; wait "$C"; cmp "$T/original.json" "$T/repeat.json"
if [ "${2:-}" = --generate ]; then
    xz -zc "$T/original.json" >"$D/original.json.xz"
    xz -zc "$T/net.json" >"$D/net.json.xz"
else
    cmp "$T/original.json" <(xz -dc "$D/original.json.xz")
    cmp "$T/net.json" <(xz -dc "$D/net.json.xz")
fi
if [ "${2:-}" = --generate ]; then
    python -B "$D/atlas.py" "$S" "$D/scope.json.xz" "$D/original.json.xz" >"$D/delta.json"
else
    python -B "$D/atlas.py" "$S" "$D/scope.json.xz" "$D/original.json.xz" | cmp - "$D/delta.json"
fi
python -B "$D/typed_net.py" "$S" "$D/net.json.xz" | cmp - "$D/typed-net.json"
