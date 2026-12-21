#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
root="$w/net-source"
if [[ ${2:-full} == --focused ]]; then
    mkdir "$t/files"
    python3 -B "$d/scope.py" "$p" "$root" "$t/files" > "$t/roster.json"
    root="$t/files"
else
    [[ ${2:-full} == full ]]
    xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
fi
python3 -B "$d/extend.py" "$p/EXP1795/inspect.inc" "$p/EXP1802/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$root" "$t/roster.json" |
    python3 -B "$d/check.py" "$p" "$p/EXP1795/proof-v.json.xz"
