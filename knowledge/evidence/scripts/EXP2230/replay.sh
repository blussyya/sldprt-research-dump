#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); q=${2:-"$D/sources.json"}
S="$W/research/knowledge/evidence/scripts"
node "$D/read.cjs" "$W/reader-7fc7a2e" "$S" "$q" | python -B "$D/check.py" "$S"
