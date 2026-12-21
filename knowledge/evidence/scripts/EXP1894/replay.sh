#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); a=$(realpath "$3"); b=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$t/roster"
node "$d/read.cjs" "$r" "$s" "$a" "$b" "$t/roster"
