#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
base=${2:-"$s/EXP2257"}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$base/prepare.py" "$s" "$t" "$base"
node "$t/source.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
   python3 -B "$d/check.py"
