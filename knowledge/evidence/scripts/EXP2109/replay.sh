#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/prior"
python3 -B "$d/inject.py" "$s" "$d" > "$t/read.cjs"
PICK="$d/scope.json" node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/prior" |
    python3 -B "$d/check.py" "$s"
