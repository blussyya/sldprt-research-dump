#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
p1826="$p/EXP1826/net.json"
echo "deb408cade27699dc34d63440f8ab15c2519a16180f19b5f6544d0918bbc3958  $p1826" | sha256sum -c --status
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$d/inject.py" "$p/EXP1795/inspect.inc" "$d/tolerances.inc" "$p/EXP1802/plane.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster.json" |
python3 -B "$d/check.py" "$p/EXP1795/proof-v.json.xz" "$p1826"
