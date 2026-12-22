from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import json
import math
import struct
import sys

scale=1<<1075
def words(h):
    return tuple(v for v, in struct.iter_unpack('>d',bytes.fromhex(h)))

def fixed(x):
    z=Fraction(x)*scale
    assert z.denominator==1
    return z.numerator

def cell(x):
    if x==0:
        return (-1,0) if math.copysign(1,x)<0 else (0,1)
    ends=[fixed(math.nextafter(x,y))+fixed(x) for y in (-math.inf,math.inf)]
    assert all(n%2==0 for n in ends)
    return tuple(n//2 for n in ends)

def determinant(P,Q,R,S):
    u=tuple(q-p for p,q in zip(P,Q));v=tuple(r-p for p,r in zip(P,R));w=tuple(s-p for p,s in zip(P,S))
    return (u[0]*(v[1]*w[2]-v[2]*w[1]) + u[1]*(v[2]*w[0]-v[0]*w[2]) + u[2]*(v[0]*w[1]-v[1]*w[0]))

def bounds(cells):
    assert [len(c) for c in cells]==[8,8,8,8]
    lo=minval=None
    hi=maxval=None
    for P,Q,R,S in product(*cells):
        d=determinant(P,Q,R,S)
        if lo is None or d<lo:lo,minval=d,(P,Q,R,S)
        if hi is None or d>hi:hi,maxval=d,(P,Q,R,S)
    assert lo is not None and hi is not None and lo<=hi
    assert determinant(minval[1],minval[0],minval[2],minval[3])==-lo
    assert determinant(maxval[1],maxval[0],maxval[2],maxval[3])==-hi
    return lo,hi

def bin3(n):
    assert n>0
    return n.bit_length()-1-3*1075

r=json.load(sys.stdin)
assert {z['code'] for z in r}=={629,3400}
out=[]
for z in r:
    t,=z['frames']
    a=t['localGeometry']; assert a['completeShells']
    rows=[]
    for f in a['faces']:
        if f['surfaceType']!='PLANE':continue
        g=f['planeRaw']; pts={i:words(h) for i,h in g['Q']}
        ids=sorted(pts)
        if len(ids)<4:continue
        L={i:tuple(map(fixed,Q)) for i,Q in pts.items()}
        C={i:tuple(product(*(cell(x) for x in Q))) for i,Q in pts.items()}
        K=[]
        for x in combinations(ids,4):
            d=determinant(*(L[i] for i in x))
            if d:K.append((abs(d),x,d))
        if not K:
            # Every literal point is at its stored cell center. All zero
            # determinants therefore supply a common coplanarity control.
            rows.append(dict(face=f['face'],points=len(ids),allLiteralPointsCoplanar=True,
                interpretedLiteralPlaneAccepts=f['allLiteralPlanePoints'],setsWithLiteralNonzero=0))
            continue
        cases=[]
        for _,x,d in sorted(K,key=lambda j:(-j[0],j[1])):
            lo,hi=bounds(tuple(C[i] for i in x))
            assert lo<=d<=hi
            if lo>0 or hi<0:
                low=min(abs(lo),abs(hi)); high=max(abs(lo),abs(hi))
                q=dict(pointIDs=list(x),strictSign=1 if lo>0 else -1,signedDeterminantCellRangeExcludesZero=True,
                       lowerAbsLog2BinCubicMetres=bin3(low),upperAbsLog2BinCubicMetres=bin3(high))
                cases.append(q)
        rows.append(dict(face=f['face'],points=len(ids),allLiteralPointsCoplanar=False,
            interpretedLiteralPlaneAccepts=f['allLiteralPlanePoints'],setsWithLiteralNonzero=len(K),
            setsWithStrictSignAcrossCells=len(cases),strongestCheckedExclusion=cases[0] if cases else None))
    out.append(dict(h=z['h'],code=z['code'],expanded=t['expandedDigest'],completeOwnShells=a['completeShells'],faces=rows))
old,=[r for r in out if r['code']==629]
control,=[r for r in out if r['code']==3400]
miss={j['face']:j for j in old['faces'] if not j['allLiteralPointsCoplanar']}
assert set(miss)=={18,125,215,228,237}
assert {k:v['setsWithStrictSignAcrossCells'] for k,v in miss.items()}=={18:1,125:240,215:0,228:0,237:1}
assert sum(j['interpretedLiteralPlaneAccepts'] for j in old['faces'])==6
assert len(control['faces'])==6 and all(j['allLiteralPointsCoplanar'] and j['interpretedLiteralPlaneAccepts'] for j in control['faces'])
print(json.dumps(out,sort_keys=True,separators=(',',':')))
