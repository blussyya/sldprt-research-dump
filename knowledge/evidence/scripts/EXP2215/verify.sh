#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python -B "$S/EXP2181/rank.py" "$S" >"$T/rank" &
E=$!
python -B "$D/make.py" "$S" >"$T/check.cjs"; cat "$D/finish.inc" >>"$T/check.cjs"
bash "$D/replay.sh" "$W" original | cmp - "$D/original.json" &
A=$!
bash "$D/replay.sh" "$W" net | python -B "$D/holdout.py" "$D/native-original.json" | cmp - "$D/net.json" &
B=$!
node "$T/check.cjs" "$W/reader-7fc7a2e" "$S" "$W/research" "$D/original.json" | cmp - "$D/native-original.json" &
C=$!
node "$T/check.cjs" "$W/reader-7fc7a2e" "$S" "$W/net-source/parts" "$D/net.json" | cmp - "$D/native-net.json" &
F=$!
wait "$A"; wait "$B"; wait "$C"; wait "$F"; wait "$E"
python -B "$D/scope.py" "$S" "$T/rank" | cmp - "$D/scope.json"
python -B "$D/propose.py" "$D/scope.json" "$D/native-original.json" | cmp - "$D/proposal.json"
