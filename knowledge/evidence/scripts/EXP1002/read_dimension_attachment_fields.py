"""Read checked dimension tail fields without assigning unknown vector roles."""
from collections import Counter,defaultdict
import gzip
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root,maps,ranges=map(Path,sys.argv[1:4])
geometry='--geometry' in sys.argv[4:]
Q=defaultdict(list)
for r in json.loads(gzip.decompress(ranges.read_bytes())):
    Q[r[0]].append(r)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

def unit(v):
    return all(math.isfinite(x)for x in v) and abs(math.hypot(*v)-1)<=1e-12

def finite(v):
    return all(math.isfinite(x)for x in v)

counts=defaultdict(Counter)
rows=[]
for f in inputs(root,maps):
    for r in Q.pop(f['sha'],()):
        d,i,c,q,a,*_=r
        b=f['streams'][i]['data']
        n=a-q
        assert n in (282,310)
        X=counts[n]
        X['records']+=1
        xyz=[vec(b,q+j)for j in (56,80,104,128)]
        n0=vec(b,q)
        m=struct.unpack_from('<d',b,q+40)[0]
        sentinel=struct.unpack_from('<d',b,q+48)[0]
        n1=vec(b,q+194) if n==310 else None
        if not finite([m,sentinel,*[x for r in xyz for x in r]]) or not unit(n0):
            X['badNumericFields']+=1
            continue
        X['exactMinusOne']+=sentinel==-1
        X['nonzeroScalar']+=bool(m)
        copied=n==310 and m>0 and b[q+40:q+48]==b[q+298:q+306]
        X['positiveExactCopy']+=copied
        X['zeroWithPositiveFooter']+=n==310 and not m and struct.unpack_from('<d',b,q+298)[0]>0
        second=n1 is not None and unit(n1)
        X['unitSecond']+=second
        for h in (-2,2):
            if n==310:
                X['unitSecondShift'+str(h)]+=unit(vec(b,q+194+h))
        straight=xyz[0]==xyz[1] and xyz[2]==xyz[3] and m>0 and abs(math.dist(xyz[0],xyz[2])-m)<=1e-9
        center=xyz[0]==xyz[2] and math.hypot(*xyz[0])>1e-9
        row=dict(file=d,stream=i,code=c,endOfStrings=q,width=n,value=m,copied=copied,secondUnit=second,
                 repeatedEndpoints=straight,centerCandidate=center,minusOne=sentinel==-1)
        if straight:
            e=sub(xyz[2],xyz[0])
            u=tuple(x/math.hypot(*e)for x in e)
            row.update(lengthErrorMetres=abs(math.hypot(*e)-m),firstAxisProjection=abs(dot(e,n0)),
                       secondAxisProjection=abs(dot(e,n1))if second else None,
                       secondParallelError=math.hypot(*cross(n1,u))if second else None,
                       firstSecondDot=abs(dot(n0,n1))if second else None)
            X['repeatedEndpointLength']+=1
            X['firstVectorIsNotMeasurement']+=abs(row['firstAxisProjection']-m)>1e-9
            X['secondVectorGivesMeasurement']+=second and abs(row['secondAxisProjection']-m)<=1e-9
        if geometry:
            row.update(finiteVertices=xyz)
        rows.append(row)
assert not Q
print(json.dumps(dict(counts=counts,rows=rows),indent=1))
