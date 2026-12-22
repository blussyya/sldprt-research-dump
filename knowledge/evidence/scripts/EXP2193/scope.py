from pathlib import Path
import json
import lzma
import sys

s=Path(sys.argv[1]); z=json.load(lzma.open(s/'EXP2182/proof.json.xz'))['rows']
t={q['h']:sorted({r['edge'] for r in q['mismatchingUses'] if r['tolerantShape']}) for q in z if q['role']=='negative'}
t={h:s for h,s in t.items() if s}
assert len(t)==3 and sum(map(len,t.values()))==53
b=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
print(json.dumps({'rows':[r|{'targets':t[r['h']]} for r in b if r['h'] in t]},separators=(',',':')))
