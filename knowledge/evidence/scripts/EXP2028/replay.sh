#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
if [[ $mode == original ]]; then
    xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope.json"
    xz -dc "$s/EXP1688/proof.json.xz" >"$t/frame-proof.json"
    python3 -B "$s/EXP1995/inspect.py" "$s/EXP1745/read.cjs" >"$t/base.cjs"
    python3 -B "$d/inject.py" original "$t/base.cjs" >"$t/read.cjs"
    node "$t/read.cjs" "$r" "$s" "$f" "$t/scope.json" "$t/frame-proof.json" |
        python3 -B "$d/check.py" original "$s/EXP1977/residual.ndjson.xz" "$s/EXP1689/proof.json.xz"
elif [[ $mode == net ]]; then
    xz -dc "$s/EXP1448/checked.json.xz" >"$t/scope.json"
    python3 -B "$d/inject.py" net "$s/EXP1744/read-net.cjs" >"$t/read.cjs"
    node "$t/read.cjs" "$r" "$s" "$f" "$t/scope.json" |
        python3 -B "$d/check.py" net
else
    exit 2
fi
