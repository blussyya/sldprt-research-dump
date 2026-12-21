#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd);r=$(realpath "$1");s=$(realpath "$2");f=$(realpath "$3")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
node "$s/EXP1570/read_pairs.cjs" "$r" "$f" "$s/EXP1930/scope.json" |
 python3 -B "$s/EXP1570/check_pairs.py" "$s/EXP1930/scope.json" >"$t/pairs.json"
node "$d/reach.cjs" "$r" "$s" "$f" "$t/pairs.json"
