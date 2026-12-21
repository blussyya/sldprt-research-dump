#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
if [[ $mode == original ]]; then
    node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$d/scope.json" original |
        python3 -B "$d/check.py" "$s" original "$d/scope.json" >"$t/probes"
    cmp "$t/probes" "$d/original-probes.json"
    node "$d/native.cjs" "$r" "$s" "$f" "$t/probes" | cmp - "$d/native-certified.json"
else
    [[ $mode == net ]]
    python3 -B - "$s/EXP1448/checked.json.xz" <<'PY' >"$t/scope"
import json,lzma,sys
q=json.load(lzma.open(sys.argv[1]))['rows']
print(json.dumps(dict(rows=[[x['h'],0] for x in q if x['group']=='net' and 9000<=x['code']<=17000]),sort_keys=True,separators=(',',':')))
PY
    sed 's/if((!net\&\&!wanted.has(h))||seen.has(h))/if(!wanted.has(h)||seen.has(h))/' "$s/EXP1990/read-rf.cjs" >"$t/read.cjs"
    node "$t/read.cjs" "$r" "$f" "$t/scope" net |
        python3 -B "$d/check.py" "$s" net "$t/scope" | cmp - "$d/net-probes.json"
fi
