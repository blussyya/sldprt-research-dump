#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$s" > "$t/native.cjs"
case "$mode" in
original)
  b=$(realpath "$3")
  python3 -B "$d/scope.py" "$b" > "$t/scope.json"
  cmp "$d/checked-scope.json" "$t/scope.json"
  node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope.json" > "$t/streams.ndjson"
  python3 -B "$d/pose.py" "$s" "$t/streams.ndjson" "$t/scope.json" > "$t/candidates.json"
  cmp "$d/checked-candidates.json" "$t/candidates.json"
  node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/candidates.json" | python3 -B "$d/reduce.py" > "$t/proof.json"
  cmp "$d/original-proof.json" "$t/proof.json"
  python3 -B "$d/propose.py" "$s" "$t/proof.json" "$t/candidates.json" "$t/audit.json" | cmp - "$d/delta.json"
  cmp "$t/audit.json" "$d/audit.json"
  ;;
net)
  python3 -B "$d/net-scope.py" "$s" "$w/net-source/parts" > "$t/scope.json"
  cmp "$d/net-scope.json" "$t/scope.json"
  node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$w/net-source/parts" "$t/scope.json" |
     python3 -B "$d/net-scan.py" "$s" > "$t/candidates.json"
  cmp "$d/net-candidates.json" "$t/candidates.json"
  node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/candidates.json" | python3 -B "$d/reduce.py" | cmp - "$d/net-proof.json"
  ;;
*) exit 2 ;;
esac
