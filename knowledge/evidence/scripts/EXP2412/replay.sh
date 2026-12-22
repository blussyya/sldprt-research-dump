#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d);trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/scope"
python3 -B "$d/make.py" "$s" >"$t/probe.cjs"
node "$t/probe.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope"
