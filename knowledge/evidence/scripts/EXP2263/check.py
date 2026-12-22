from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json
import math
import struct
import sys

S=Path(sys.argv[1])
p=S/'EXP2258/check.py'
exec(compile(p.read_text().split('r=json.load(sys.stdin)',1)[0],str(p),'exec'),globals())

def dot(x,y):
    return sum(a*b for a,b in zip(x,y))

def linear_bounds(line):
    low,high=Q(0),Q(1)
    for a,c in line:
        if a>0:high=min(high,Q(c,a))
        elif a<0:low=max(low,Q(c,a))
        elif c<0:return None
    return (low,high) if low<=high else None

def two_variable(ineq):
    horizontal=[];lower=[];upper=[]
    for a,b,c in ineq:
        if not b:horizontal.append((a,c))
        elif b<0:lower.append((a,b,c))
        else:upper.append((a,b,c))
    assert lower and upper
    horizontal.extend((a*g-f*b,c*g-h*b) for a,b,c in lower for f,g,h in upper)
    x0=linear_bounds(horizontal)
    if x0 is None:return None
    x=sum(x0)/2
    L=max((c-a*x)/b for a,b,c in lower)
    H=min((c-a*x)/b for a,b,c in upper)
    assert L<=H
    y=(L+H)/2
    assert all(a*x+b*y<=c for a,b,c in ineq)
    return x,y

def chart(boxes,axis,signs):
    j,k=[i for i in range(3) if i!=axis]
    lo=[tuple(q[0] if d>0 else q[1] for q,d in zip(b,signs)) for b in boxes]
    hi=[tuple(q[1] if d>0 else q[0] for q,d in zip(b,signs)) for b in boxes]
    inequalities=[(-1,0,0),(1,0,1),(0,-1,0),(0,1,1)]
    for l,h in product(lo,hi):
        a=sub3(l,h)
        inequalities.append((signs[j]*a[j],signs[k]*a[k],-signs[axis]*a[axis]))
    q=two_variable(inequalities)
    if q is None:return None
    N=[Q(signs[axis])]*3;N[j],N[k]=q[0]*signs[j],q[1]*signs[k]
    lo_plane=max(dot(N,a) for a in lo);hi_plane=min(dot(N,a) for a in hi)
    assert lo_plane<=hi_plane
    offset=(lo_plane+hi_plane)/2
    return N,offset,lo,hi

def sub3(a,b):return tuple(x-y for x,y in zip(a,b))

def check_words(ch,encoded):
    N,d,lo,hi=ch
    for P,Q0,src in zip(lo,hi,encoded):
        off_P=dot(N,P);off_Q=dot(N,Q0)
        t=(d-off_P)/(off_Q-off_P) if off_Q!=off_P else Q(1,2)
        assert 0<=t<=1
        where=[]
        for a,b,x,n in zip(P,Q0,src,N):
            if n==0:y=Q(fixed(x))
            else:y=a+t*(b-a)
            assert min(a,b)<=y<=max(a,b)
            where.append(y)
            if y==0:
                if x!=0:return False
            elif struct.pack('>d',float(y/scale))!=struct.pack('>d',x):
                return False
        assert dot(N,where)==d
    return True

assert two_variable([(-1,0,0),(1,0,1),(0,-1,0),(0,1,1),(1,1,0)])==(0,0)
assert two_variable([(-1,0,0),(1,0,1),(0,-1,0),(0,1,1),(1,1,-1)]) is None
all_rows=[]
for z in json.load(sys.stdin):
    f,=z['frames']
    g=f['localGeometry']; phases=[]
    for a in g['faces']:
        if a['surfaceType']!='PLANE':continue
        p=sorted(dict(a['planeRaw']['Q']).items())
        if len(p)<4:continue
        encoded=[words(h) for _,h in p]
        boxes=[tuple(map(cell,q)) for q in encoded]
        accepted=[]
        for axis,sgn in product(range(3),product((-1,1),repeat=3)):
            C=chart(boxes,axis,sgn)
            if C is not None:accepted.append(check_words(C,encoded))
        if a['allLiteralPlanePoints']:assert accepted
        phases.append(dict(face=a['face'],distinctPoints=len(p),literalPlaneAccepts=a['allLiteralPlanePoints'],
            chartsTested=24,closedCellFeasibleCharts=len(accepted),constructedTiesEvenCompatibleCharts=sum(accepted)))
    all_rows.append(dict(h=z['h'],code=z['code'],expanded=f['expandedDigest'],faces=phases))
assert {x['code'] for x in all_rows}=={629,3400}
old,=[x for x in all_rows if x['code']==629]
miss={i['face']:i for i in old['faces'] if not i['literalPlaneAccepts']}
assert set(miss)=={18,20,117,125,199,215,228,237}
assert {f for f,r in miss.items() if not r['closedCellFeasibleCharts']}=={18,125,237}
assert {f for f,r in miss.items() if r['constructedTiesEvenCompatibleCharts']}=={20,117,199,215,228}
print(json.dumps(all_rows,sort_keys=True,separators=(',',':')))
