#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); p=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mode=$4
{ xz -dc "$p/EXP1933/residual.ndjson.xz" > "$t/residual"; }
export RESIDUAL="$t/residual" RESIDUAL_SHA=676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64
python3 -B "$d/inject.py" "$p/EXP1862/inspect.inc" > "$t/inspect"
if [ "$mode" = original ]; then
 xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
 xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
 python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
 node "$t/read.cjs" "$r" "$p" "$3" "$t/scope" "$t/frames" | python3 -B "$d/check.py" "$p"
else
 test "$mode" = net
 xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
 printf 'const key=(h,i,j)=>h+":"+i+":"+j;\n' > "$t/net-inspect"
 cat "$t/inspect" >> "$t/net-inspect"
 python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/net-inspect" net "$d/net.inc" > "$t/read.cjs"
 node "$t/read.cjs" "$r" "$p" "$3" "$t/roster" | python3 -B "$d/net.py"
fi
