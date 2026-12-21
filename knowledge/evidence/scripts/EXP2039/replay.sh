#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
mode=${2:-narrow}; t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/all"
case "$mode" in
  broad) cp "$t/all" "$t/roster";;
  narrow) python -c 'import json,sys; a=json.load(open(sys.argv[1]));a["rows"]=[r for r in a["rows"] if r["group"]=="net" and r["h"].startswith("16b47c73")];assert len(a["rows"])==1; print(json.dumps(a))' "$t/all" > "$t/roster";;
  *) exit 2;;
esac
python -B "$d/inject.py" "$s" > "$t/inspect.inc"
python -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$s/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$r" "$s" "$w/net-source/parts" "$t/roster" |
  python -B "$d/compare.py" "$s" "$mode" | cmp - "$d/proof.json"
