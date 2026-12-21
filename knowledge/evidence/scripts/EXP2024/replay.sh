#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
for mode in original net; do
    if [[ $mode == original ]]; then root=$o; else root=$n; fi
    python3 -B - "$s/EXP1448/checked.json.xz" "$mode" >"$t/files.json" <<'PY'
import json,lzma,sys
with lzma.open(sys.argv[1]) as f:
    a=sorted(x['h'] for x in json.load(f)['rows'] if x['group']==sys.argv[2])
print(json.dumps(a,separators=(',',':')))
PY
    node "$d/scan.cjs" "$r" "$root" "$t/files.json" >"$t/scan.json"
    cmp "$t/scan.json" "$d/scan-$mode.json"
    node "$d/owners.cjs" "$r" "$s" "$root" "$t/scan.json" | cmp - "$d/owners-$mode.json"
done
python3 -B "$s/EXP1991/rebuild-scope-index.py" "$s" "$t/atlas1702.json"
python3 -B "$d/propose.py" "$s" "$t/atlas1702.json" "$t/delta.json" | cmp - "$d/counts.json"
cmp "$d/delta.json" "$t/delta.json"
