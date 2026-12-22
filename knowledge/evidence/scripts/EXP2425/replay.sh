#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
p="$s/EXP2172"
prior=${2:-"$s/EXP2424/proof.json"}
echo "77cd6b796177b36d24298d3a599eb527b1dedf28e1deb57b2818b7d592001d52  $prior" | sha256sum -c - >/dev/null
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s"; sha256sum -c "$p/inputs.sha256" >/dev/null)
python3 -B "$p/scope.py" "$s" | jq --slurpfile p "$prior" '($p[0].rows | map(select(.geometric=="endpoints compatible" or .raw=="endpoints compatible") | .h)) as $h | map(select(.h as $k | $h | index($k)))' > "$t/scope"
node "$p/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$prior"
