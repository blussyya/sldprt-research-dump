#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
if [[ $mode == original ]]; then
    pick="$d/scope.json"
else
    [[ $mode == net ]]
    python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$t/original-ids"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1])))]),separators=(',',':')))
PY
    pick="$t/original-ids"
fi
node "$s/EXP2013/read.cjs" "$r" "$f" "$pick" "$mode" |
    python3 -B "$d/tuples.py" "$s" "$mode" "$d/scope.json"
