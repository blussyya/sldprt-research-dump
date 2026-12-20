#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$s/EXP1617/census.json.xz" >"$tmp/knot-census.json"
export CAPACITY="$tmp/knot-census.json"
for mode in check compare_operator;do
 case "$mode" in check)report=proof;; compare_operator)report=operator-proof;; esac
 cat "$s/EXP1460/native-input.cjs" "$here/read.cjs" |
  node - "$@" "$tmp/membership.json" |
  python3 -B "$here/$mode.py" | cmp - "$here/$report.json"
done
bash "$here/independent/replay.sh" "$@"
