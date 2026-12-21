#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; R="$W/reader-7fc7a2e"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
for mode in original net; do
    python -B "$D/select.py" "$S" "$mode" >"$T/scope.json"
    root="$W/research"; if [ "$mode" = net ]; then root="$W/net-source/parts"; fi
    node "$D/read.cjs" "$R" "$root" "$T/scope.json" original |
        python -B "$D/check.py" "$S" "$T/scope.json" >"$T/$mode.json"
    if [ "${2:-}" = --generate ]; then
        xz -zc "$T/$mode.json" >"$D/$mode.json.xz"
    else
        cmp "$T/$mode.json" <(xz -dc "$D/$mode.json.xz")
    fi
done
