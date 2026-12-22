#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); g=$2
S="$W/research/knowledge/evidence/scripts"
if [ "$g" = original ]; then f="$W/research"; scope=scope; else f="$W/net-source/parts"; scope=original-ids; fi
node "$S/EXP2013/read.cjs" "$W/reader-7fc7a2e" "$f" "$S/EXP2099/$scope.json" "$g" | python -B "$D/check.py" "$S" "$g"
