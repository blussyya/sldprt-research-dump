#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ] && [ "$#" -ne 4 ]; then
    echo 'usage: materialize.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES [LATER_EVIDENCE_SCRIPTS]' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$e/current-scope.json.xz" >"$tmp/scope.json"
xz -dc "$e/proof.json.xz" >"$tmp/proof.json"
bash "$e/replay.sh" "$1" "$2" "$3" --ranges "${4:-$2}" |
    python3 -B "$e/propose.py" "$tmp/scope.json" "$tmp/proof.json" 1681
