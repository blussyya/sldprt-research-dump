#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3")
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scope.py" "$s" > "$t/scope"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/selected"
cat "$s/EXP1460/native-input.cjs" "$d/read.cjs" | node - "$r" "$s" "$o" "$o" "$t/selected" "$t/scope"
