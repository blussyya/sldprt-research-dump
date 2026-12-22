#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
p="$s/EXP2166"
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$d/patch.py" "$s/EXP2225/check.py" "$d" > "$t/check.py"
python3 -B "$p/scope.py" "$s" | jq '[.[]|select(.code==18000)]' > "$t/roster"
node "$p/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" |
    python3 -B "$t/check.py" "$s"
