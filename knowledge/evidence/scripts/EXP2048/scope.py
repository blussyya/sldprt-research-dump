from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,lzma,sys
S=Path(sys.argv[1]);p=S/'EXP1448/checked.json.xz'
d=json.loads(lzma.decompress(p.read_bytes()));assert len(d['rows'])==1217 and not d['unreadable']
C=Counter();scope=[]
for q in d['rows']:
    old=q['sel']
    if old['selected'] is None:
        C[(q['group'],'no selected numeric scope')]+=1;continue
    assert not q['primaryUnreadable']
    if q['primaryFaces']:
        C[(q['group'],'primary faces')]+=1;continue
    C[(q['group'],'zero counted primary faces')]+=1;scope.append(q)
assert len(scope)==36
print(json.dumps(dict(basis=sha256(p.read_bytes()).hexdigest(),rows=scope,screen=[[*k,v]for k,v in sorted(C.items())]),separators=(',',':'),sort_keys=True))
