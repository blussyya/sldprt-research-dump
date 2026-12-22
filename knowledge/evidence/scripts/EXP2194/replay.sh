#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1"); g=$2
S="$W/research/knowledge/evidence/scripts"; T=$(mktemp -d);trap 'rm -rf "$T"' EXIT
sed 's@|Definition@|(?:swXmlContents\\/)?KeyWords(?:__ZLB)?|Config-\\d+-ResolvedFeatures@g' "$S/EXP2013/read.cjs" >"$T/read.cjs"
if [ "$g" = original ]; then f="$W/research"; scope="$D/scope.json"; else f="$W/net-source/parts"; scope="$S/EXP2099/original-ids.json"; fi
node "$T/read.cjs" "$W/reader-7fc7a2e" "$f" "$scope" "$g" | python -B "$D/check.py" "$S" "$g" "$D/scope.json"
