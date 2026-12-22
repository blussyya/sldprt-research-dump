#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$d" "$t"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$t/inject.py" "$s" "$t" | python3 -B "$s/EXP2192/augment.py" "$s" | sed "s/if(host.name!==.PLANE.)return rec;/if(!['PLANE','CYLINDER'].includes(host.name))return rec;/"; } > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" | python3 -B "$d/check.py" "$s" "$d/cohort.json"
