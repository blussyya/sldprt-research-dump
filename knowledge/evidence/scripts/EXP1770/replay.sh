#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
    echo 'usage: replay.sh READER BASE_SCRIPTS LATER_SCRIPTS ORIGINAL_FIXTURES NET_ROOT' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$3")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 "$p/EXP1761/compose.py" "$p/EXP1756/peer.py" "$p/EXP1761/factor.inc" > "$t/1761.py"
python3 "$d/compose.py" "$t/1761.py" "$d/distance.inc" > "$t/peer.py"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frame.json"
xz -dc "$p/EXP1745/proof.json.xz" > "$t/1745.json"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/selected.json"
{ cat "$s/EXP1460/native-input.cjs" "$p/EXP1756/check.inc"; } |
 P1745="$t/1745.json" FRAMES="$t/frame.json" PEER="$t/peer.py" BSPLINE="$p/EXP1745/check.py" node - "$r" "$s" "$4" "$5" "$t/selected.json"
