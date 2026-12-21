#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
node "$S/EXP1586/read_original.cjs" "$R" "$W/research" "$D/component-scope.json" |
  python3 -B "$D/candidates.py" "$S" "$D/component-scope.json" >"$T/candidates"
python3 -B "$D/native-source.py" "$S" >"$T/check-native.cjs"
node "$T/check-native.cjs" "$R" "$S" "$W/research" "$T/candidates" |
  python3 -B "$D/verify.py" "$T/candidates" | cmp - "$D/proof.json"
node "$S/EXP1586/read_original.cjs" "$R" "$W/research" "$D/drafting-scope.json" |
  python3 -B "$D/drafting.py" "$S" original "$D/drafting-scope.json" | cmp - "$D/drafting-original.json"
printf '[]\n' >"$T/no-excluded"
node "$S/EXP1586/read_net.cjs" "$R" "$W/net-source/parts" "$T/no-excluded" |
  python3 -B "$D/drafting.py" "$S" net | cmp - "$D/drafting-net.json"
python3 -B "$D/propose.py" "$S" "$D" | cmp - "$D/delta.json"
