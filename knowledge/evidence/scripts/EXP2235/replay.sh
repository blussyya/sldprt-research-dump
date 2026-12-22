#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); g=$2
S="$W/research/knowledge/evidence/scripts"; T=$(mktemp -d);trap 'rm -rf "$T"' EXIT
python -B "$S/EXP2215/make.py" "$S" | python -B "$D/patch.py" >"$T/read.cjs"
cat "$D/finish.inc" >>"$T/read.cjs"
if [ "$g" = original ]; then f="$W/research"; else f="$W/net-source/parts"; fi
node "$T/read.cjs" "$W/reader-7fc7a2e" "$S" "$f" "$S/EXP2215/$g.json"
