#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1")
node "$d/check.cjs" "$w/reader-7fc7a2e" "$w/research/knowledge/evidence/scripts" "$w/research" "$w/net-source/parts" |
  cmp - "$d/proof.json"
