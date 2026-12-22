#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
(cd "$s"; sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP2271/original.json.xz" > "$t/original.json"
python3 -B "$d/select.py" "$t/original.json" >"$t/scope"
python3 -B "$d/make.py" "$s" "$d" >"$t/native.cjs"
node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/evaluate.py" "$s"
