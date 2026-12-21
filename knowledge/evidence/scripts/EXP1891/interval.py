import json,struct,sys
from fractions import Fraction as Q
from functools import cache
from math import inf,isfinite,nextafter

@cache
def cell(w):
    x=struct.unpack('>d',bytes.fromhex(w))[0]
    assert isfinite(x)
    a,b=nextafter(x,-inf),nextafter(x,inf)
    assert isfinite(a) and isfinite(b)
    return (Q(a)/2+Q(x)/2,Q(b)/2+Q(x)/2)
def lohi(x):return min(x),max(x)
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def minus(a,b):return a[0]-b[1],a[1]-b[0]
def times(a,b):return lohi([x*y for x in a for y in b])
def square(a):return (0 if a[0]<=0<=a[1] else min(a[0]**2,a[1]**2),max(a[0]**2,a[1]**2))
def dot(a,b):return sum_ranges(times(x,y) for x,y in zip(a,b))
def sum_ranges(seq):
    out=(Q(0),Q(0))
    for x in seq:out=plus(out,x)
    return out
def cross(a,b):return [minus(times(a[(i+1)%3],b[(i+2)%3]),times(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
def norm(a):return sum_ranges(map(square,a))
def out(a):return 'positive' if a[0]>0 else 'negative' if a[1]<0 else 'overlap'
def comparison(kind,d,x,r):
    if kind=='LINE':return [out(z) for z in cross(d,x)]
    if kind=='PLANE':return [out(dot(d,x))]
    return [out(minus(norm(cross(d,x)),times(square(r),norm(x))))]

from pathlib import Path
exec(Path(__file__).with_name('affine.inc').read_text())

orig={r['h']:r for r in json.load(open(sys.argv[1]))}
def examine(q):
    raw=q.pop('rounding')
    assert q==orig[q['h']]
    rows=[]
    for name,e,f,vertex,P,C,xyz,origin,direction,radius in raw:
        d=tuple(map(minus,map(cell,xyz),map(cell,origin)));axis=tuple(map(cell,direction))
        res=comparison(name,d,axis,cell(radius) if radius else None)
        rows.append([name,e,f,vertex,P,C,res])
    from collections import defaultdict
    from itertools import combinations
    groups=defaultdict(dict)
    for row in raw:
        k,e,f,vertex,p,c,xyz,origin,axis,r=row
        groups[k,c][p]=row
    pairs=[]
    for (k,c),byP in sorted(groups.items()):
      for a,b in combinations(byP.values(),2):
        _,_,_,_,pa,_,x,o,axis,_=a
        _,_,_,_,pb,_,y,v,other,_=b
        assert o==v and axis==other
        df=tuple(map(minus,map(cell,x),map(cell,y))); z=tuple(map(cell,axis))
        if k=='LINE': comp=[out(w) for w in cross(df,z)]
        elif k=='PLANE':comp=[out(dot(df,z))]
        else:
          # Equal radial distance to the same cylinder cancels the shared radius.
          # ||(x-O)×z||² - ||(y-O)×z||² = ((x-y)×z)·((x+y-2O)×z).
          m=tuple(minus(plus(cell(i),cell(j)),times((2,2),cell(k))) for i,j,k in zip(x,y,o))
          comp=[out(dot(cross(df,z),cross(m,z)))]
        pairs.append([k,c,pa,pb,comp])
    return dict(h=q['h'],config=q['config'],streamDigest=q['streamDigest'],expandedDigest=q['expandedDigest'],rows=rows,pairs=pairs,sharedRelaxation=solve(raw,q['h']))
print(json.dumps([examine(q) for q in json.load(sys.stdin)],separators=(',',':'),sort_keys=True))
