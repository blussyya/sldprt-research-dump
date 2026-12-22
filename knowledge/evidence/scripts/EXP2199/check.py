from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations
from math import inf, isfinite, nextafter
import json
from pathlib import Path
import struct
import sys

A,B=[json.loads(Path(p).read_bytes()) for p in sys.argv[1:3]]
S=Path(sys.argv[3]); cohort=json.loads(S.read_bytes())['rows']
expected={(r['h'],i) for r in cohort for i in r['monitoredPoint']}

def read(w):return tuple(struct.unpack('>d',bytes.fromhex(v))[0] for v in w)
def box(x):
    a,b=nextafter(x,-inf),nextafter(x,inf)
    assert isfinite(a) and isfinite(b)
    t=Q(x)
    return (Q(a)+t)/2,(Q(b)+t)/2

def radd(a,b):return a[0]+b[0],a[1]+b[1]
def rmul(a,b):
    r=[x*y for x in a for y in b]
    return min(r),max(r)
def rsub(a,b):return a[0]-b[1],a[1]-b[0]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def neg(a):return tuple(-x for x in a)
I=[[Q(i==j) for i in range(3)] for j in range(3)]

def solve(rows):
    m=[[*a,b] for a,b in rows]
    for i in range(3):
        j=next((t for t in range(i,3) if m[t][i]),None)
        if j is None:return None
        m[j],m[i]=m[i],m[j]
        t=m[i][i];m[i]=[q/t for q in m[i]]
        for j in range(3):
            if j!=i:
                t=m[j][i];m[j]=[q-t*v for q,v in zip(m[j],m[i])]
    return [r[-1] for r in m]

def feasible(P,rows,relax):
    guards=[(tuple(e),z) for e,(a,z) in zip(I,P)]+[(neg(e),-a) for e,(a,z) in zip(I,P)]
    for N,B,E in rows:
        l,h=E if relax else (Q(0),Q(0))
        guards.extend([(N,-B-l),(neg(N),B+h)])
    for tri in combinations(guards,3):
        v=solve(tri)
        if v is not None and all(dot(a,v)<=b for a,b in guards):return True
    return False

in_groups=defaultdict(dict)
for q in A+B:
    key=(q['h'],q['point']);assert key in expected
    j=q['plane'];p=in_groups[key].get(j)
    if p:
        assert all(p[k]==q[k] for k in ('P','O','N','code','config'))
    else:in_groups[key][j]=q
assert set(in_groups)==expected
counts=Counter();results=[]
for (h,i),vals in sorted(in_groups.items()):
    pts={tuple(r['P']) for r in vals.values()};k,=pts
    P0=read(k);P=tuple(map(Q,P0));PB=tuple(box(x) for x in P0)
    delta=tuple(rsub(x,(q,q)) for x,q in zip(PB,P));a=[];r0=[]
    for j,r in sorted(vals.items()):
        o,n=map(read,[r['O'],r['N']]);O,N=tuple(map(Q,o)),tuple(map(Q,n));assert any(N)
        ob,nb=[tuple(map(box,v)) for v in (o,n)]
        DO=[rsub(b,(x,x)) for b,x in zip(ob,O)];DN=[rsub(b,(x,x)) for b,x in zip(nb,N)]
        D=[rsub(b,(x,x)) for b,x in zip(PB,O)]
        E=(Q(0),Q(0))
        for x,y,w,z in zip(DN,D,nb,DO):E=radd(E,rsub(rmul(x,y),rmul(w,z)))
        B0=dot(N,[p-o for p,o in zip(P,O)])
        a.append((N,B0,E));r0.append(j)
    exact=all(not b for _,b,_ in a)
    fixed=[feasible(delta,[t],False) for t in a];relaxed=[feasible(delta,[t],True) for t in a]
    j0=feasible(delta,a,False);j1=feasible(delta,a,True)
    assert not exact or j0
    assert not j0 or j1
    assert not j1 or all(relaxed)
    counts['points']+=1;counts['planesAtPoints']+=len(a)
    counts['multipleAttachedPlanes']+=len(a)>1
    counts['jointFixedPass']+=j0;counts['jointOuterStripPass']+=j1
    counts['fixedSingletonFails']+=sum(not r for r in fixed)
    counts['fixedJointOnlyFailures']+=all(fixed) and not j0
    counts['outerStripJointOnlyFailures']+=all(relaxed) and not j1
    q=next(iter(vals.values()));results.append(dict(h=h,point=i,planes=r0,config=q['config'],code=q['code'],
                  exact=exact,fixedSingleton=fixed,outerStripSingleton=relaxed,jointFixed=j0,jointOuterStrip=j1))
exec(compile(Path(__file__).with_name('shared.inc').read_text(), 'shared.inc', 'exec'))
print(json.dumps(dict(counts=counts,rows=results,sharedOriginTests=shared_origins(in_groups),closedSignedZeroTests=shared_origins(in_groups,interior='closedSigned'),strictInteriorUnsignedZeroTests=shared_origins(in_groups,interior='interiorUnsigned'),strictInteriorSignedZeroTests=shared_origins(in_groups,interior='interiorSigned'),narrowInteriorSignedZeroTests=shared_origins(in_groups,interior='narrowSigned'),deepInteriorSignedZeroTests=shared_origins(in_groups,interior='deepSigned')),sort_keys=True,separators=(',',':')))
