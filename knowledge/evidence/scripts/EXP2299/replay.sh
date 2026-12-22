#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
cmp "$s/EXP2292/proof.json" "$d/prior.json"
cmp "$s/EXP2296/proof.json" "$d/directed-prior.json"
cmp "$s/EXP2298/proof.json" "$d/anchor-prior.json"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/prepare.py" "$s" "$d" "$t"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$t/inject.py" "$s" "$t" | python3 -B "$s/EXP2192/augment.py" "$s" | sed "s/if(host.name!==.PLANE.)return rec;/if(!['PLANE','CYLINDER'].includes(host.name))return rec;/"; } > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/roster" | python3 -B "$d/check.py" "$s" "$d/cohort.json"
