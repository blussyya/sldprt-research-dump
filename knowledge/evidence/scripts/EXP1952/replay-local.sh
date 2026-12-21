#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
S=$(realpath "$1")
R=$(realpath "$2")
O=$(realpath "$3")
N=$(realpath "$4")
base=$(realpath "$5")
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python "$here/scope.py" "$base" "$S" > "$out/original-scope.json"
cmp "$here/scoped.json" "$out/original-scope.json"
node "$here/compare.cjs" "$R" "$S" "$O" "$out/original-scope.json" | python "$here/reduce.py" > "$out/orig.json"
cmp "$here/proof.json" "$out/orig.json"
python "$here/net-fixtures.py" "$S" "$N" > "$out/net-scope.json"
node "$S/EXP1570/read_pairs.cjs" "$R" "$N" "$out/net-scope.json" | python "$here/net.py" > "$out/net.json"
cmp "$here/net-proof.json" "$out/net.json"
