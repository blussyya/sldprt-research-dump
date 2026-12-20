from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import struct
import sys

p=Path(sys.argv[1])/'EXP1552'/'check.py'
mod={}
exec(compile(p.read_text().split('P=json.load(sys.stdin)')[0],str(p),'exec'),mod)
bezier=mod['bezier']


def vector(x):
    return tuple(map(F,x))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def rat(a):
    return [a.numerator,a.denominator]


def abs_extrema(coeff):
    v=[a/b for a,b in coeff]
    lo,hi=min(v),max(v)
    return max(abs(lo),abs(hi)), (lo>0)-(hi<0)


def split(coeff):
    rows=[coeff]
    while len(rows[-1])>1:
        rows.append([((l[0]+r[0])/2,(l[1]+r[1])/2) for l,r in zip(rows[-1],rows[-1][1:])])
    return [r[0] for r in rows],[r[-1] for r in rows[::-1]],rows[-1][0]


def certificate(coeff,depth):
    assert all(w>0 for _,w in coeff)
    maximum,sign=abs_extrema(coeff)
    if depth==0:
        _,_,p=split(coeff)
        return abs(p[0]/p[1]),maximum,[sign]
    l,r,_=split(coeff)
    a,b,c=certificate(l,depth-1)
    x,y,z=certificate(r,depth-1)
    assert max(b,y)<=maximum
    return max(a,x),max(b,y),c+z


def classify(bounds,words):
    l,h=bounds
    out={}
    for k,entry in words.items():
        bits=entry['word'] if entry is not None else None
        if bits is None:
            out[k]=['omitted',None]
        elif bits=='c2bc928f996e0000':
            out[k]=['null sentinel',entry]
        else:
            t=F(struct.unpack('>d',bytes.fromhex(bits))[0])
            out[k]=['zero' if not t else 'negative' if t<0 else
                 'strictly exceeds upper bound' if t*t>h else
                 'strictly below lower bound' if t*t<l else 'overlaps checked interval',entry]
    return out


def check(p):
    d,n,w=p['degree'],p['count'],p['dim']
    assert w==(4 if p['rational'] else 3) and len(p['controls'])==n*w
    assert len(p['knots'])==len(p['mult'])
    K=[F(k) for k,m in zip(p['knots'],p['mult']) for _ in range(m)]
    assert K==sorted(K) and len(K)==n+d+1 and K[d]<K[n]
    C=[vector(p['controls'][j:j+w])+((F(1),) if w==3 else ()) for j in range(0,n*w,w)]
    assert all(x[3]>0 for x in C)
    plane,=[a for a in p['fs'] if a['kind']=='PLANE']
    swept,=[a for a in p['fs'] if a['kind']=='SWEPT_SURF']
    O,A=vector(plane['geom']['p']),vector(plane['geom']['n'])
    n2=dot(A,A)
    assert n2>0
    cells=[]
    end=[]
    for i in range(d,n):
        if K[i]==K[i+1]:
            continue
        H=bezier(K[i],K[i+1],i,d,K,C)
        assert all(x[3]>0 for x in H)
        coeff=[(dot(A,sub(c[:3],tuple(o*c[3] for o in O))),c[3]) for c in H]
        l,u,sign=certificate(coeff,6)
        assert u>=l>=0
        assert certificate(coeff,4)[1]>=u
        l=max(l,abs(coeff[0][0]/coeff[0][1]),abs(coeff[-1][0]/coeff[-1][1]))
        cells.append([i,rat(l*l/n2),rat(u*u/n2),[sign.count(k) for k in (-1,0,1)]])
        end.append((H[0],H[-1]))
    v=sub(tuple(x/end[0][0][3] for x in end[0][0][:3]),tuple(x/end[-1][1][3] for x in end[-1][1][:3]))
    seam=dot(v,v)
    lo,hi=(max(F(*x[j]) for x in cells) for j in (1,2))
    assert lo>0 and hi>=lo
    assert not any(p['vertexPointers'])
    words={'edgeTolerance':p['edgeToleranceWord'],'planeFaceTolerance':plane['toleranceWord'],
           'sweptFaceTolerance':swept['toleranceWord'],'bodyResolution':p['bodyResolutionWord']}
    return {**{k:p[k] for k in ('h','code','group','config','edge','basis','body','primaryDigest')},
        'planeFace':plane['faceId'],'sweptFace':swept['faceId'],'degree':d,'rational':p['rational'],
        'vertexTolerance':'no raw vertex pointers',
        'sourceBasisDigest':hashlib.sha256(json.dumps([p['knots'],p['mult'],p['controls']],separators=(',',':')).encode()).hexdigest(),
        'maximumDistanceSquaredMetres':[rat(lo),rat(hi)],'cells':cells,
        'seamDistanceSquaredMetres':rat(seam),'planeComparison':classify((lo,hi),words),
        'seamComparison':classify((seam,seam),words)}


out=[check(p) for p in json.load(sys.stdin)]
assert len(out)==12
print(json.dumps(out,sort_keys=True,separators=(',',':')))
