#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
if [[ $mode == original ]]; then def=orig-scope; else [[ $mode == net ]]; def=net-scope; fi
p=${3:-"$d/$def.json.xz"}
if [[ $p == *.xz ]]; then xz -dc "$p" >"$t/scope"; p="$t/scope"; fi
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
python3 -B "$d/make.py" "$s" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$p"
