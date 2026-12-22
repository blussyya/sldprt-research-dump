#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
(cd "$s"; sha256sum -c "$s/EXP2266/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2266/prepare.py" "$s" "$s/EXP2266" "$t"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$t/inject.py" "$s" "$t" | python3 -B "$s/EXP2192/augment.py" "$s" | sed "s/if(host.name!==.PLANE.)return rec;/if(!['PLANE','CYLINDER'].includes(host.name))return rec;/"; } > "$t/read.cjs"
python3 -B "$d/inject.py" "$s" "$d" "$d/charts.inc" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" | python3 -B "$t/check.py" "$s" "$s/EXP2266/cohort.json" > "$t/results"
sed -n '1p' "$t/results" | cmp - "$s/EXP2266/proof.json"
sed -n '2p' "$t/results"
