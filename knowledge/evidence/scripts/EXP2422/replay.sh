#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
p="$s/EXP2172"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
(cd "$s"; sha256sum -c "$p/inputs.sha256" >/dev/null)
python3 -B "$p/scope.py" "$s" | jq --slurpfile p "$p/proof.json" '($p[0].sources | map(select(any(.rows[]; .status=="ellipseFrameWithheld")) | .h)) as $h | map(select(.h as $k | $h | index($k)))' > "$t/scope"
node "$p/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
 python3 -B "$d/check.py" "$s" "${2:-$s/EXP2419/proof.json}"
