"""Check projected lengths in independently framed display tails."""
from collections import Counter,defaultdict
import gzip
import json
import lzma
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root,maps,source,prior=map(Path,sys.argv[1:])
earlier={(r[0][:8],r[1],r[3]) for r in json.loads(gzip.decompress(prior.read_bytes()))}
W=defaultdict(set)
for d,i,code,a,_,end,*_ in json.loads(lzma.decompress(source.read_bytes()))['rows']:
    assert (d,i,a) not in earlier
    W[d,i].add((code,a,end))

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

def scalar(b,a):
    return struct.unpack_from('<d',b,a)[0]

def unit(v):
    return all(math.isfinite(x)for x in v) and abs(math.hypot(*v)-1)<=1e-12

def dot(v,w):
    return sum(x*y for x,y in zip(v,w))

rows=[]
counts=defaultdict(Counter)
T=1e-9
for f in inputs(root,maps):
    h=f['sha']
    for s in f['streams']:
        i,b=s['id'],s['data']
        for code,a,end in sorted(W.pop((h[:8],i),())):
            assert f['version']==code and unit(vec(b,a))
            n=end-a
            assert n in (282,310)
            V=[vec(b,a+j)for j in (56,80,104,128)]
            assert all(math.isfinite(x)for p in V for x in p)
            low=scalar(b,a+40)
            r=dict(file=h,stream=i,code=code,at=a,width=n,minusOne=scalar(b,a+48)==-1,
                   fourZeroPoints=all(x==0 for p in V for x in p),pointPairsRepeat=V[0]==V[1]and V[2]==V[3])
            if n==310:
                u,v=vec(b,a),vec(b,a+194)
                r.update(secondUnit=unit(v),secondExactlyZero=all(x==0 for x in v),
                         copiedFirstValue=low>0 and b[a+40:a+48]==b[a+298:a+306],
                         copiedFirstWithZeroPoints=low>0 and b[a+40:a+48]==b[a+298:a+306] and r['fourZeroPoints'],
                         shiftedSecondUnit=any(unit(vec(b,a+194+j))for j in (-2,2)))
                d=tuple(y-x for x,y in zip(V[0],V[2]))
                L=math.hypot(*d)
                if r['pointPairsRepeat']and L>1e-12:
                    assert low==0 and r['secondUnit']
                    angle=math.atan2(abs(dot(u,d)),abs(dot(v,d)))
                    projected=abs(dot(v,d))
                    value,footer=scalar(b,a+274),scalar(b,a+298)
                    r.update(chordMetres=L,projectedMetres=projected,firstComponentMetres=abs(dot(u,d)),
                             projectedFieldMetres=value,lastField=footer,angleFromAxisRadians=angle,
                             projectedMatch=abs(value-projected)<=T,
                             projectionShiftControl=abs(value-(projected+1e-6))<=T,
                             lastEqualsLength=abs(footer-L)<=T,lastEqualsProjection=abs(footer-projected)<=T,
                             lastZero=footer==0,projectedFieldZero=value==0)
            else:
                r['middleUnitCandidate']=any(unit(vec(b,a+j))for j in range(152,258))
            C=counts[n]
            C['records']+=1
            C['distinctRepeatedPairs']+=('chordMetres' in r)
            C.update(k for k,v in r.items()if isinstance(v,bool)and v)
            rows.append(r)
assert not W
print(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['at']))),indent=1))
