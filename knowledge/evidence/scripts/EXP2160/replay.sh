#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s";sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2147/scope.py" "$s" > "$t/scope"
node "$s/EXP2156/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
    python3 -B "$d/check.py" "$s" "$s/EXP2156/proof.json.xz" | cmp - <(xz -dc "$d/proof.json.xz")
