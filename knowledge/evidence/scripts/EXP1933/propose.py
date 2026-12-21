from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,sys

input=lzma.open(sys.argv[2]).read()
digest=sha256(input).hexdigest()
assert digest=='b9fcefab2d0cbaa165176ce60447bcada88c9a264511c6889db256e11780da06'
L={}
for h,i,j,r in map(json.loads,input.splitlines()):
    k=h,i,j
    assert k not in L and all(b[0]>=a[1]for a,b in zip(r,r[1:]))
    L[k]=r,[v[0]for v in r]
assert len(L)==289 and sum(z-a for rr,_ in L.values()for a,z,*_ in rr)==89782
out=defaultdict(list); seen=set(); C=Counter()
for h,i,j,d,s,n,axis,p,knot,*_ in json.load(open(sys.argv[1]))['rows']:
    assert axis in ('u','v')
    ident=h,i,j,p
    assert ident not in seen; seen.add(ident)
    rr,st=L[h,i,j]
    m=bisect_right(st,p)
    hits=[v for v in rr[max(0,m-1):m+1]if v[0]<p+1 and p<v[1]]
    if not hits:
        C['precovered '+axis]+=1;continue
    [r]=hits
    assert r==[p,p+1,'NURBS_SURF.'+axis+'_knot_type','u']
    out[h,i,j].append([p,p+1,'localNurbsSurface.'+axis+'KnotTypeCode',1933,'plain'])
    C['new '+axis]+=1
assert len(seen)==1686
for r in out.values():
    r.sort()
    assert all(a[1]<=b[0] for a,b in zip(r,r[1:]))
delta=json.dumps([[h[:8],i,j,v]for (h,i,j),v in sorted(out.items())],separators=(',',':'))+'\n'
print(delta,end='')
print(json.dumps({'priorSHA256':digest,'deltaSHA256':sha256(delta.encode()).hexdigest(),'counts':C,
    'frames':len(out)},sort_keys=True,separators=(',',':')),file=sys.stderr)
