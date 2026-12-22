#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
p="$s/EXP2183"; q="$s/EXP2217/check.py"; q0="$s/EXP2227"
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1448/checked.json.xz" | jq '{rows:[.rows[]|select(.h|startswith("60f84235"))]}' > "$t/roster"
{
 cat "$s/EXP1460/native-input.cjs"
 python3 -B "$p/inject.py" "$s" "$p" | sed -e 's/5f8e9db3/60f84235/g' -e 's/\[86,155\]/[8150]/g' |
 python3 -B "$s/EXP2192/augment.py" "$s"
} > "$t/read.cjs"
python3 -B "$q0/patch.py" "$q" > "$t/check.py"
cp "$s/EXP2217"/{kernel.inc,projection.inc,e2197-proof.json} "$t"
cp "$q0"/{kernel.inc,e2226-proof.json} "$t"
python3 -B "$d/refine.py" "$q0/directed.inc" "$d/grid.inc" > "$t/directed.inc"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$d" "$t/roster" | python3 -B "$t/check.py" "$s"
