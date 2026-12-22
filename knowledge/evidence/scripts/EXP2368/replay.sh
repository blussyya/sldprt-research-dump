#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); mode=$2; d=$(cd "$(dirname "$0")" && pwd)
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then python3 -B "$s/EXP2181/rank.py" "$s" > "$rank"; fi
if [[ $mode == original ]]; then
    f="$w/research"
    python3 -B "$d/check.py" "$s" "$rank" scope > "$t/scope"
else
    [[ $mode == net ]]
    f="$w/net-source/parts"
    python3 -B - "$s/EXP186/atlas.json.xz" <<'PY2' > "$t/scope"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1])))])))
PY2
fi
python3 -B "$d/read.py" "$s/EXP2165/read.cjs" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/scope" "$mode" |
    python3 -B "$d/check.py" "$s" "$rank" "$mode"
