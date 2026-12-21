#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$s/EXP1594/native_planes.cjs" "$d/native-compare.inc" > "$t/native.cjs"
case "$mode" in
original)
  python3 -B "$d/scope.py" "$3" > "$t/scope.json"
  cmp "$d/scope.json" "$t/scope.json"
  node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$w/research" "$t/scope.json" > "$t/streams.ndjson"
  python3 -B "$d/corner.py" "$s" "$t/scope.json" < "$t/streams.ndjson" > "$t/candidates.json"
  cmp "$d/candidates.json" "$t/candidates.json"
  node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/candidates.json" | python3 -B "$d/reduce-native.py" > "$t/proof.json"
  cmp "$d/original-proof.json" "$t/proof.json"
  python3 -B "$d/propose.py" "$s" "$t/candidates.json" "$t/scope.json" "$t/proof.json" "$t/audit.json" | cmp - "$d/delta.json"
  cmp "$d/audit.json" "$t/audit.json"
  ;;
net)
  python3 -B "$d/net-scope.py" "$s" "$w/net-source/parts" "$d/scope.json" > "$t/files.json"
  cmp "$d/net-files.json" "$t/files.json"
  node "$s/EXP1570/read_pairs.cjs" "$w/reader-7fc7a2e" "$w/net-source/parts" "$t/files.json" > "$t/streams.ndjson"
  python3 -B "$d/net-scope.py" "$s" "$w/net-source/parts" "$d/scope.json" scan < "$t/streams.ndjson" > "$t/scope.json"
  cmp "$d/net-scope.json" "$t/scope.json"
  python3 -B "$d/corner.py" "$s" "$t/scope.json" < "$t/streams.ndjson" > "$t/candidates.json"
  cmp "$d/net-candidates.json" "$t/candidates.json"
  node "$t/native.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/candidates.json" | python3 -B "$d/reduce-native.py" | cmp - "$d/net-proof.json"
  ;;
*) exit 2 ;;
esac
