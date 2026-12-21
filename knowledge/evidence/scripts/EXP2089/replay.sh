#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$d/scope.py" "$s" > "$t/scope"
cmp "$t/scope" "$d/scope.json"
python3 -B "$d/scope.py" "$s" full > "$t/cohorts"
node "$s/EXP1586/read_original.cjs" "$r" "$f" "$t/scope" |
    python3 -B "$d/check.py" "$s" "$t/cohorts" | cmp - "$d/proof.json"
