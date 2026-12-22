#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP2300/original.json.xz" >"$t/roster"
pin="$t/roster"
prev="$s/EXP2301"
(cd "$prev"; sha256sum -c SHA256SUMS >/dev/null)
python3 -B "$prev/select.py" "$pin" >"$t/scope"
python3 -B "$d/inject.py" "$s" "$prev" "$d" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/split.py" "$prev/proof.json" "$t/probes" |
 python3 -B "$prev/check.py" "$s" | cmp - "$prev/proof.json"
cat "$t/probes"
