from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s,m=Path(sys.argv[1]),sys.argv[2]
if m=='original':
    b=Path(sys.argv[3]).read_bytes()
    assert sha256(b).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
    g=[r[:5]for r in json.loads(b)['rows'] if r[5:7]==['checkedCopiedName.nativeWord7','feature.name']]
    assert len(g)==153 and sum(r[4]-r[3]for r in g)==33188
elif m=='net':
    g=sorted([x['h'],None]for x in json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']if x['group']=='net')
    assert len(g)==1000
else:raise SystemExit('unknown scope')
print(json.dumps(dict(rows=g),separators=(',',':')))
