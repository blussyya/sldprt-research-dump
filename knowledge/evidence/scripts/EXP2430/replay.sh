#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
if [[ $2 == net ]]; then
 node "$d/read-visual-net.cjs" "$r" "$w/net-source/parts" | python3 -B "$d/net-prefix.py" "$s"
else
 [[ $2 == original ]]
 python3 -B "$d/check.py" "$s" scope >"$t/scope"
 node "$s/EXP1682/read.cjs" "$r" "$w/research" "$t/scope" >"$t/visual"
 python3 -B "$d/check.py" "$s" candidate <"$t/visual" >"$t/candidate"
 python3 -B "$d/build-native.py" "$s" "$d" >"$t/read.cjs"
 node "$t/read.cjs" "$r" "$s" "$w/research" "$t/candidate" >"$t/native"
 node "$d/read-header.cjs" "$r" "$w/research" "$s/EXP1682/proof.json" |
   python3 -B "$d/header.py" "$s" "$t/candidate" >"$t/header"
 python3 -B "$d/check.py" "$s" proof "$t/native" "$t/header" <"$t/visual"
fi
