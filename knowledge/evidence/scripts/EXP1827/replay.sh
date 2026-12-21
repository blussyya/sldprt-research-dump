#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; mode=${2:-original}
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$p/EXP1808/inject.py" "$p/EXP1776/inspect.inc" > "$t/old-inspect"
python3 -B "$d/inject.py" "$t/old-inspect" > "$t/inspect"
if [ "$mode" = original ]; then
    xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
    xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
    python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
    node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
        python3 -B "$d/check.py" "$mode" "$p/EXP1808/original.json.xz" "$p/EXP1776/proof.ndjson.xz"
else
    test "$mode" = net
    xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
    python3 -B "$p/EXP1776/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/tail"
    python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$t/tail" > "$t/read.cjs"
    node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster" |
        python3 -B "$d/check.py" "$mode" "$p/EXP1808/net.json.xz" "$p/EXP1776/proof.ndjson.xz"
fi
