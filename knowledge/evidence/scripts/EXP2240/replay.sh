#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"
d=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
rank=${3:-"$t/rank"}
if [[ $# == 2 ]]; then
  python3 -B "$s/EXP2181/rank.py" "$s" >"$rank"
fi
python3 -B "$s/EXP2237/audit.py" "$s" "$rank" | cmp - "$s/EXP2237/ledger.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$t/ids"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1])))]),separators=(',',':')))
PY
f="$w/research"
if [[ $mode == net ]]; then f="$w/net-source/parts"; else [[ $mode == original ]]; fi
node "$s/EXP2013/read.cjs" "$w/reader-7fc7a2e" "$f" "$t/ids" "$mode" |
  python3 -B "$d/check.py" "$s" "$rank" "$mode"
