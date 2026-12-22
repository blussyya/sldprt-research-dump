#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
prior=${2:-"$s/EXP2332"}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP2300/original.json.xz" >"$t/pin"
python3 -B "$s/EXP2310/select.py" "$t/pin" "$s" >"$t/scope"
python3 -B "$s/EXP2310/make.py" "$s" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$t/scope" "$prior"
