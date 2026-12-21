from collections import Counter
from hashlib import sha256
from pathlib import Path
import base64
import json
import struct
import sys

S=Path(sys.argv[1]).resolve()
scope={r['h']:r for r in json.load(open(sys.argv[2]))}
old=json.load(open(S/'EXP1682/proof.json'))
baseline=json.load(open(S/'EXP2095/ledger.json'))
assert baseline['offsetNamespaces']['staticExpanded']==683
r0={r['h']:r for r in old['streams']}
x=[json.loads(l)for l in sys.stdin]
assert len(x)==3
B={r['h']:r for r in x}
assert B.keys()==r0.keys()==scope.keys()
target=next(k for k in scope if k.startswith('300f9732'))

def u32(b,p):return struct.unpack_from('<I',b,p)[0]

for h,q in B.items():
    p=base64.b64decode(q['stream'],validate=True); v=base64.b64decode(q['data'],validate=True)
    assert sha256(p).hexdigest()==r0[h]['streamHash'] and sha256(v).hexdigest()==r0[h]['expandedHash']

v=base64.b64decode(B[target]['data'],validate=True)
assert v[3118:3136]==struct.pack('<I',0xffffffff)+bytes(14)
assert u32(v,3136)==10 and v[3192:3204]==struct.pack('<3I',2,1,2)
b0=tuple(u32(v,k)for k in range(3140,3180,4))
assert len(set(b0))==10
y=json.load(open(sys.argv[3]));assert [q['cfg']for q in y]==[0,1]
test=[]
for q in y:
    assert q['h']==target and q['forks']==0 and all(z['complete']for z in q['states'])
    stage=[z for z in q['states']if z['rootedOrder']]
    assert all(z['rootedBodyCount']==1 and len(z['rootedOrder'])==len(z['atoms'])==1 for z in stage)
    sequence=[]
    for z in stage:
       w,=z['rootedOrder']
       if not sequence or w!=sequence[-1]:sequence.append(w)
    assert tuple(sequence)==b0
    assert len([z for z in q['states'] if not z['rootedOrder']])==2
    original=q['states'][0]
    singleSame=bool(len(original['rootedOrder'])==1 and original['rootedOrder'][0]==b0[0])
    starts=tuple(b0[:3])
    moves=[d for d in (-4,-2,2,4)if tuple(u32(v,k+d)for k in range(3140,3152,4))==starts]
    assert singleSame and not moves and tuple(reversed(sequence))!=b0
    assert all(tuple(z['rootedOrder'])!=b0 for z in q['states'])
    test.append({**q,'headOnlyExplainsFirstAtom':singleSame,'orderedDistinctCount':len(sequence),'unshifted':True,
                 'shiftedAccepted':moves,'matchedConcurrentState':False})
a,z=3140,3152
assert any(x<=a<z<=y for x,y,*_ in scope[target]['gaps'])
assert all(y<=a or z<=x for h,i,j,x,y,*_ in old['proposed'] if h==target)
dump=dict(h=target,stream=scope[target]['i'],frame=scope[target]['j'],span=[a,z],newBytes=12,
          checkedWitnesses=test,physicalStreams=list(r0.values()),baseExpandedOutside=683,
          baseVisualStatesOutside=sum(z-a for q in scope.values()for a,z,*_ in q['gaps'])-48,
          excludedDisplayExpandedBytes=304,semantics='checked historical BODY atom words, not simultaneous membership')
assert dump['baseVisualStatesOutside']==379
print(json.dumps(dump,sort_keys=True,separators=(',',':')))
