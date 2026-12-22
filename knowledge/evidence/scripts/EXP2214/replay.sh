#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
p="$s/EXP2213"
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$p/prepare.py" "$s" "$t" "$p"
python3 -B "$d/prepare.py" "$p" "$d" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster.json" |
    python3 -B "$t/check.py" "$s"
