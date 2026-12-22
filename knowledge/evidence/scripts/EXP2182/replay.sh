#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
s=$(realpath "$2")
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/scope.json"
python3 -B "$d/inject.py" "$s" "$d" > "$t/inspect"
cat "$s/EXP1460/native-input.cjs" "$t/inspect" > "$t/read.cjs"
for zero in 0 1; do
   EXP1945_ZERO_ONLY="$zero" node "$t/read.cjs" "$1" "$s" "$3" "$4" "$t/scope.json" > "$t/$zero.json"
done
python3 -B "$d/summarize.py" "$t/0.json" "$t/1.json"
