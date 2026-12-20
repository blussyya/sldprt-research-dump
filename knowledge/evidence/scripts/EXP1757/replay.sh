#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
 echo 'usage: replay.sh READER BASE_SCRIPTS LATER_SCRIPTS ORIGINAL_FIXTURES NET_ROOT' >&2
 exit 2
fi
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$3")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frame.json"
xz -dc "$p/EXP1689/proof.json.xz" > "$t/chart.json"
xz -dc "$p/EXP1745/proof.json.xz" > "$t/1745.json"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/selected.json"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$d/target.py" "$p/EXP1749/check.inc"; } |
 P1745="$t/1745.json" CHARTS="$t/chart.json" FRAMES="$t/frame.json" PEER="$d/peer.py" BSPLINE="$p/EXP1745/check.py" node - "$r" "$s" "$4" "$5" "$t/selected.json"
