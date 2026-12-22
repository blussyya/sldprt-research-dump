#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; rank=$(realpath "$3")
s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$s/EXP2264/audit.py" "$s" "$rank" | cmp - "$s/EXP2264/ledger.json"
python3 -B "$d/build.py" "$s" "$d" "$t"
xz -dc "$s/EXP2012/scope.json.xz" >"$t/scope.json"
python3 -B - "$s" "$rank" "$t/scope.json" "$t/originals.json" <<'PY2'
from collections import defaultdict
import json,lzma,sys
from pathlib import Path
s,p,a,o=map(Path,sys.argv[1:])
K=['crossArchiveNaming.storedSecond','componentProperties.nativeBodyAtomLE32']
raw=[r for r in json.loads(p.read_bytes())['rows'] if r[5:7]==K and r[-1]=='Config-N']
rows=json.loads(a.read_bytes())['rows']
assert raw==rows
prior=defaultdict(list)
for h,i,j,rr in json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    prior[h,i].extend((a,b) for a,b,*_ in rr)
for e in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in json.loads((s/f'EXP{e}'/'proposal.json').read_bytes()):
        prior[h,i].append((a,z))
assert all(z<=p or q<=a for h,i,c,a,z,*_ in raw for p,q in prior[h,i])
o.write_text(json.dumps(sorted(json.load(lzma.open(s/'EXP186/atlas.json.xz')))))
PY2
if [[ $mode == original ]]; then
  f="$w/research"
  node "$s/EXP1586/read_original.cjs" "$r" "$f" "$t/scope.json" |
    python3 -B "$t/original.py" "$s" "$t/scope.json" >"$t/candidates"
else
  [[ $mode == net ]]; f="$w/net-source/parts"
  node "$s/EXP1586/read_net.cjs" "$r" "$f" "$t/originals.json" |
    python3 -B "$t/net.py" "$s" >"$t/candidates"
fi
node "$t/native.cjs" "$r" "$s" "$f" "$t/candidates"
