#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [ "$#" -ge 3 ]; then rank="$3"; else
 rank="$t/rank"; python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"
fi
test "$(sha256sum "$rank" | cut -d' ' -f1)" = e77a08ed2ff308dfe6cd2c6d3a651e68085f6e3a05ebd3d65e4712a3182ce2ba
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$d/scope.py" "$rank" > "$t/scope"
if [ "$mode" = original ]; then f="$w/research"; else f="$w/net-source/parts"; fi
node "$s/EXP1990/read-rf.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
  python3 -B "$d/slots.py" "$s" "$rank" "$mode"
