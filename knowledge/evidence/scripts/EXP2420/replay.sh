#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
p="$s/EXP2172"
prior=${2:-"$s/EXP2419/proof.json"}
echo "0b7885df7f6ae4a9be38319cf09b65c254600d1aec90a7e4a782a36100b6c098  $prior" | sha256sum -c - >/dev/null
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s"; sha256sum -c "$p/inputs.sha256" >/dev/null)
python3 -B "$p/scope.py" "$s" | jq --slurpfile p "$prior" '($p[0].rows | map(select(all(.vertices[]; (.geometric.rangeSigns|min)<=0 and (.geometric.rangeSigns|max)>=0)) | .h)) as $h | map(select(.h as $k | $h | index($k)))' > "$t/scope"
node "$p/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$prior"
