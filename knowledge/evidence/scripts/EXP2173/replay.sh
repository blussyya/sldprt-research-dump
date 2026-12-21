#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
(cd "$s";sha256sum -c "$d/inputs.sha256" >/dev/null)
node "$d/check.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" | cmp - "$d/proof.json"
