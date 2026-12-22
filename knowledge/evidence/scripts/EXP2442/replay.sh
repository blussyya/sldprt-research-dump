#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); m=$2
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
p=${3:-"$s/EXP2399/$m.json"}
[[ $m == original || $m == net ]]
f="$w/research"; if [[ $m == net ]]; then f="$w/net-source/parts"; fi
python3 -B "$d/check.py" "$s" "$p" scope > "$t/scope"
node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" |
  python3 -B "$d/check.py" "$s" "$p" "$m"
