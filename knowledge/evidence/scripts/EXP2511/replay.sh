#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
test "$(git -C "$w/reader-7fc7a2e" rev-parse HEAD)" = 7fc7a2ef7e6567f1b3360a39a019e6d87377764b
(cd "$s" && sha256sum --quiet -c "$d/inputs.sha256")
node -e "$(cat "$d/check.cjs")" -- "$w/reader-7fc7a2e" "$w/research" "$s"
