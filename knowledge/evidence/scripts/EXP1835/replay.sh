#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
e=${2:-"$p/EXP1831"}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
(cd "$e" && sha256sum -c SHA256SUMS >/dev/null)
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$p/EXP1809/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$e/extend.py" "$t/base" "$e/ruling.inc" > "$t/ruling"
python3 -B "$p/EXP1834/inject.py" "$t/ruling" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
python3 -B "$d/extend.py" "$p/EXP1834/check.py" "$d/rounding.inc" > "$t/check.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
    python3 -B "$t/check.py" "$p" "$e/proof.json" > "$t/out"
head -1 "$t/out" | cmp - "$p/EXP1834/result.json"
sed -n '2p' "$t/out"
