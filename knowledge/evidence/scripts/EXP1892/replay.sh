#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); p=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$d/inspect.inc" original > "$t/original.cjs"
node "$t/original.cjs" "$r" "$p" "$o" "$t/scope" "$t/frames" > "$t/original.json"
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$d/inspect.inc" net "$p/EXP1887/tail.inc" > "$t/net.cjs"
node "$t/net.cjs" "$r" "$p" "$n" "$t/roster" > "$t/net.json"
python3 -B "$d/report.py" "$t/original.json" "$t/net.json"
