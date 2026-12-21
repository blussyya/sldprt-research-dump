#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
(cd "$s" && sha256sum -c "$d/inputs.sha256" >/dev/null)
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
node "$d/read.cjs" "$r" "$s" "$w/research" "$t/frames" | python -B "$d/check.py" "$s" > "$t/proof"
cmp "$t/proof" <(xz -dc "$d/proof.json.xz")
python -B "$d/summary.py" "$s" "$t/proof" | cmp - "$d/summary.json"
