from pathlib import Path
import json
import lzma
import sys

s=Path(sys.argv[1]); check=json.load(lzma.open(s/'EXP2182/proof.json.xz'))['rows']
L={r['h']:{p['point'] for p in r['mismatchingUses']} for r in check
   if r['role']=='negative' and not any(q['cellExcludes'] for q in r['mismatchingUses'])}
assert len(L)==3 and sum(map(len,L.values()))==14
rows=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']; m=[r|{'monitoredPoint':sorted(L[r['h']])} for r in rows if r['h'] in L];assert len(m)==3
print(json.dumps(dict(rows=m),separators=(',',':')))
