#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s=$w/research/knowledge/evidence/scripts
p="$s/EXP2183"; prior="$s/EXP2192"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" | jq '{rows:[.rows[]|select(.h|startswith("60f84235"))]}' > "$t/roster"
e=$(python3 -B "$d/choose.py" "$d/census.json")
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$p/inject.py" "$s" "$p" | sed -e 's/5f8e9db3/60f84235/g' -e "s/\[86,155\]/$e/g" | python3 -B "$prior/augment.py" "$s"; } > "$t/read.cjs"
sed -e 's/\bsplit\b/peerKnots/g' -e "s/assert guard=='periodicAxis' and plain is None/assert guard is None and plain is not None/" -e 's/assert len(result)==2/assert len(result)==3/' -e "/assert x\['peerDomainEveryAffinePiece'\]/c\    if not x['peerDomainEveryAffinePiece']:\n        result.append(x|{'comparison':out,'fullAffinePairRefusal':'outside literal peer domain'});continue" -e "s/    assert bp\[0\]<bp\[1\] and bs\[0\]<bs\[1\]/    assert bp[0]<bp[1] and bs[0]<bs[1]/" "$prior/check.py" > "$t/check.py"
python3 -B "$d/refine.py" "$prior/curve_bound.inc" > "$t/curve_bound.inc"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$d" "$t/roster" | python3 -B "$t/check.py" "$s"
