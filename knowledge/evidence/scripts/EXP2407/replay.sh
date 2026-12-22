#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/build.py" "$s" "$d" "$t"
xz -dc "$s/EXP2012/scope.json.xz" > "$t/scope.json"
if [[ $mode == original ]]; then
  f="$w/research"
  node "$s/EXP1586/read_original.cjs" "$r" "$f" "$t/scope.json" |
    python3 -B "$t/original.py" "$s" "$t/scope.json" > "$t/candidates"
else
  [[ $mode == net ]]; f="$w/net-source/parts"
  xz -dc "$s/EXP186/atlas.json.xz" | jq -c keys > "$t/originals.json"
  node "$s/EXP1586/read_net.cjs" "$r" "$f" "$t/originals.json" |
    python3 -B "$t/net.py" "$s" > "$t/candidates"
fi
node "$t/native.cjs" "$r" "$s" "$f" "$t/candidates"
