#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
p="$s/EXP2183"; q="$s/EXP2192"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" | jq '{rows:[.rows[]|select(.h|startswith("60f84235"))]}' > "$t/roster"
e=$(jq -c '[.[]|select(.h|startswith("60f84235"))|select(any(.sides[];.kind=="PLANE") and any(.sides[];.kind=="B_SURFACE" and .pd==2))|.edge]' "$s/EXP2193/census.json")
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$p/inject.py" "$s" "$p" | sed -e 's/5f8e9db3/60f84235/g' -e "s/\[86,155\]/$e/g" | python3 -B "$q/augment.py" "$s"; } > "$t/read.cjs"
python3 -B "$d/patch.py" "$s" "$d" > "$t/check.py"; cp "$q/curve_bound.inc" "$d/finite.inc" "$t/"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$d" "$t/roster" | python3 -B "$t/check.py" "$s"
