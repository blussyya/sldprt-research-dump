#!/usr/bin/env bash
set -euo pipefail
E=$(cd "$(dirname "$0")" && pwd)
S=$2
{ cat "$S/EXP1460/native-input.cjs" "$E/read_line_trims.cjs"; } |
  node - "$@" "$E/scope.json" |
  python3 -B "$E/check_width.py"
