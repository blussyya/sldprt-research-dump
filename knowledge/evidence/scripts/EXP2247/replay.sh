#!/usr/bin/env bash
set -euo pipefail
W=$(realpath "$1"); mode=$2
D=$(cd "$(dirname "$0")" && pwd); S="$W/research/knowledge/evidence/scripts"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
rank=${3:-"$T/rank"}
if [[ $# == 2 ]]; then python3 -B "$S/EXP2181/rank.py" "$S" >"$rank"; fi
python3 -B "$S/EXP2237/audit.py" "$S" "$rank" | cmp - "$S/EXP2237/ledger.json"
python3 -B - "$S/EXP186/atlas.json.xz" <<'PY2' >"$T/ids"
import json,lzma,sys
print(json.dumps(dict(rows=[[h] for h in sorted(json.load(lzma.open(sys.argv[1])))])))
PY2
F="$W/research"
if [[ $mode == net ]]; then F="$W/net-source/parts"; else [[ $mode == original ]]; fi
reader="$S/EXP2165/read.cjs"
if [[ ${4:-direct} == repeat ]]; then
  [[ $mode == original ]]
  python3 -B - "$S" <<'PY3' >"$T/repeat.cjs"
from pathlib import Path
import sys
s=Path(sys.argv[1]); a=(s/'EXP1593/read_config_drafting.cjs').read_text()
rule=next(t for t in (s/'EXP2165/read.cjs').read_text().splitlines()
          if t.startswith('const appropriate='))
a='\n'.join(rule if t.startswith('const appropriate=') else t for t in a.splitlines())
assert a.count('[h,code,rows]')==1
print(a.replace('[h,code,rows]','[h,code,rows,v.history.map(x=>x.version)]'))
PY3
  reader="$T/repeat.cjs"
fi
node "$reader" "$W/reader-7fc7a2e" "$F" "$T/ids" "$mode" |
  python3 -B "$D/check.py" "$S" "$rank" "$mode"
