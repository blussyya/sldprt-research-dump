from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

def load(x):return json.load(open(x))
records={(h,i,j,c):(a,b,tuple(slots),cause) for h,i,j,c,_,_,_,a,b,n,_,_,slots,cause in load(sys.argv[1])['targets']}
raw=Path(sys.argv[3]).read_bytes()
h0=sha256(raw).hexdigest()
assert h0=='21c058180bb330650c0b9755ffe5a4e64cadab438da3e0c915262a36e18419d8'
L={}
for h,i,j,r in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in L and all(x[1]<=y[0] for x,y in zip(r,r[1:]))
    L[k]=(r,[t[0] for t in r])
assert len(L)==289
P=load(sys.argv[2])
assert all(v==0 for k,v in P['counts'].items() if k.endswith('control overlaps'))
slots=defaultdict(set);roles=defaultdict(set);F={}
for h,i,j,c,row,s,r,col,sign,t,formula,label,kind in P['nonExcluded']:
    a,b,admitted,why=records[h,i,j,c]
    assert s in admitted and 0<=row<(b-a)//32
    assert sign==1 and col==2*s+r
    if why!='zero':assert label=='exact';continue
    assert label=='strict'
    slots[h,i,j,c,s].add((row,r))
    roles[h,i,j,c,s].add(r)
    F[h,i,j,c,s]=kind
C=Counter();pairs=[];D=defaultdict(list)
for (h,i,j,c,s),rr in sorted(slots.items()):
    k=h,i,j,c,s
    a,b,_,_=records[h,i,j,c]
    if roles[k]!={0,1}:
        C['single role words withheld']+=len(rr)
        continue
    C['both-role pairs']+=1; added=0
    ranges,starts=L[h,i,j]
    for row,r in sorted(rr):
        p=a+32*row+16*s+8*r
        w=bisect_right(starts,p)
        hit=[v for v in ranges[max(0,w-1):w+1] if v[0]<p+8 and p<v[1]]
        if not hit:
            C['existing witness labels retained']+=1;continue
        [x]=hit
        assert x[0]<=p<p+8<=x[1] and x[2:]==['INTERSECTION_DATA.values','f']
        D[h,i,j].append([p,p+8,f'intersectionData.sampledSupport{s}Component{r}BE64',1890,'plain'])
        added+=1;C['new '+F[k]+' words']+=1
    pairs.append([*k,F[k],len(rr),added])
for v in D.values():
    v.sort()
    assert all(x[1]<=y[0] for x,y in zip(v,v[1:]))
delta=json.dumps([[*k,v] for k,v in sorted(D.items())],separators=(',',':'))+'\n'
print(delta,end='')
print(json.dumps({'ledger':h0,'deltaSHA256':sha256(delta.encode()).hexdigest(),'counts':C,'pairs':pairs},sort_keys=True,separators=(',',':')),file=sys.stderr)
