#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3"); mode=$4
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
if [[ $mode == original ]]; then
    scope="$d/scope.json"
else
    [[ $mode == net ]]
    python3 -B "$d/scope.py" "$s" >"$t/scope"
    scope="$t/scope"
fi
node "$s/EXP1990/read-rf.cjs" "$r" "$f" "$scope" original |
    python3 -B "$d/check.py" "$s" "$mode" "$scope"
