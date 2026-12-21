#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B - "$s/EXP2036/$mode.json" <<'PY' >"$t/scope.json"
import json,sys
print(json.dumps(dict(rows=[list(x)for x in sorted({tuple(r[:2])for r in json.load(open(sys.argv[1]))['rows']})])))
PY
python3 -B "$d/inject.py" "$s/EXP1990/read-rf.cjs" >"$t/read.cjs"
if [[ $mode == original ]]; then
    node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$t/scope.json" original |
        python3 -B "$d/seed-input.py" "$s/EXP2036/original.json" "$t/wanted.json"
    node "$d/typed-config.cjs" "$s" "$r" "$f" "$t/wanted.json" >"$t/typed.ndjson"
else
    : >"$t/typed.ndjson"
fi
node "$t/read.cjs" "$r" "$f" "$t/scope.json" original |
    python3 -B "$d/check.py" "$s" "$mode" "$t/typed.ndjson"
