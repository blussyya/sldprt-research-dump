from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json,subprocess,sys

S=Path(sys.argv[1]); here=Path(__file__).parent
assert sys.argv[2:]==['net','1547eec8']
raw=json.load(sys.stdin)
assert len(raw)==1
f=raw[0]
angles=json.load(open(S/'EXP1985/certified.json'))
assert angles['file']==f['h'] and angles['config']==f['config']
cert={tuple(r[:4]):r[4:] for r in angles['angularWitnesses']}
rows=[]
for v in f['presence']:
    x=v.pop()
    for row,offset,xyz,u,w,shapes,shifts,four,eight in x:
        data,c=v[:2]
        hit=cert.pop((data,c,row,offset))
        a,=[r for r in v[15] if r[:4]==[1,row,3,1]]
        assert all(a[4]) and not any(y for d,y in a[5])
        assert [t[0] for t in shapes]==[x[0] for x in v[11]]
        assert four[:32]=='c2bc928f996e0000'*2 and four[32:]==u+w
        rows.append([data,c,row,offset,v[11],four,eight])
assert not cert and len(rows)==6
check=subprocess.check_output([sys.executable,'-B',str(here/'audit.py'),str(S),'net','1547eec8'],
                              input=json.dumps(raw,separators=(',',':')).encode())
assert sha256(check).hexdigest()=='5c76240a90f5608ed59da997ac4f7fe4169cb1a9717f75ce282580fa913fc06b'
counts=Counter(); pairs=[]
for a,b in combinations(rows,2):
    same=a[4]==b[4]
    w4=a[5]==b[5]
    w8=a[6] is not None and a[6]==b[6]
    counts['sameOrderedTypedSupport' if same else 'differentOrderedTypedSupport']+=1
    if w4:counts['equalFour']+=1
    if w8:counts['equalEight']+=1
    if w4 or w8:pairs.append([a[:5],b[:5],same,w4,w8])
print(json.dumps({'file':f['h'],'rootedPartialWindows':len(rows),'pairCounts':counts,
                  'orderedIdentities':[x[:5] for x in rows],'equalWords':pairs},
                 separators=(',',':'),sort_keys=True))
