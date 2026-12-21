import json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1])
a=json.load(lzma.open(s/'EXP1702/proof.json.xz'))['rows']
ids={r['h'] for r in a if r['g']=='net' and r['active'] is None}
assert len(ids)==10
q=json.load(lzma.open(s/'EXP1448/checked.json.xz'))
print(json.dumps({'rows':[r for r in q['rows'] if r['h'] in ids]}))
