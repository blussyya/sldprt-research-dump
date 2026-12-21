#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
for m in original net; do
  if [[ "$m" == original ]]; then root=$o; else root=$n; fi
  python3 -B "$d/scope.py" "$s" "$m" >"$t/scope.json"
  node "$s/EXP1990/read-rf.cjs" "$r" "$root" "$t/scope.json" original |
     python3 -B "$d/extract.py" "$s" "$m" "$t/scope.json" | cmp - "$d/$m-pairs.json"
done
node "$d/native.cjs" "$r" "$s" "$o" "$d/original-pairs.json" | cmp - "$d/owned-original.json"
python3 -B "$s/EXP1991/rebuild-scope-index.py" "$s" "$t/index.json" >&2
python3 -B "$d/propose.py" "$s" "$t/index.json" "$t/delta.json" | cmp - "$d/counts.json"
xz -dc "$d/delta.json.xz" | cmp - "$t/delta.json"
