#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
p=$s/EXP2048
if [[ ${2:-cold} == cold ]]; then
 python3 -B "$p/scope.py" "$s" > "$t/scope"
 node "$p/replay-archive.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" > "$t/census"
 cmp "$t/census" <(xz -dc "$p/census.json.xz")
else
 [[ $2 == published ]]; xz -dc "$p/census.json.xz" >"$t/census"
fi
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$t/census" "$w/research" "$w/net-source/parts" |
 python3 -B "$d/check.py" "$s" "$t/census"
