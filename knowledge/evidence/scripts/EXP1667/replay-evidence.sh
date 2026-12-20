#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay-evidence.sh READER EVIDENCE_SCRIPTS DUMP_FIXTURES NET_FIXTURES' >&2
    exit 2
fi
e=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
node "$e/read_spans.cjs" "$r" "$o" "$s/EXP1665/census-orig.json" >"$tmp/orig.json"
node "$e/read_spans.cjs" "$r" "$n" "$s/EXP1665/census-net.json" >"$tmp/net.json"
python3 -B "$e/propose.py" "$tmp/orig.json" "$tmp/net.json" "$s/EXP1661" "$s/EXP1641"
