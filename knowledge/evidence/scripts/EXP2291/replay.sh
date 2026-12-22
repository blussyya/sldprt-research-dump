#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; rank=$(realpath "$3")
s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2264/audit.py" "$s" "$rank" | cmp - "$s/EXP2264/ledger.json"
if [[ $mode == original ]]; then
 f="$w/research"; python3 -B "$d/select.py" "$s" "$rank" "$mode" >"$t/scope"
else
 [[ $mode == net ]]; f="$w/net-source/parts"
 python3 -B "$s/EXP1913/net-scope.py" "$s" "$f" | python3 -B "$d/select.py" "$s" "$rank" "$mode" >"$t/scope"
fi
python3 -B "$d/build.py" "$s" "$d" >"$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$f" "$t/scope"
