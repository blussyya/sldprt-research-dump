"""Apply exact REGION and SHELL header roles and signed native field bytes."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
def rel(n,name):
    d=p/f'EXP{n}'
    b=(d/name).read_bytes()
    C={f:h for h,f in [x.split(maxsplit=1) for x in (d/'SHA256SUMS').read_text().splitlines()]}
    assert sha256(b).hexdigest()==C[name]
    return lzma.decompress(b) if name.endswith('.xz') else b

prior=rel(1865,'residual.ndjson.xz')
summary=json.loads(rel(1865,'summary.json'))
digest=sha256(prior).hexdigest()
assert digest==summary['residualSHA256']=='1d09abc43947e980e646bc5b186bbc2fed862e354d1db678d62493ddf56e213d'
def frame(q):
    return tuple(q[k] for k in ('h','stream','frame'))
scope={frame(q):q for q in json.load(lzma.open(p/'EXP1670/proof.json.xz'))['frames']}
off=defaultdict(list)
a={}
allowed={'REGION.owner','REGION.type','SHELL.edge','SHELL.vertex'}
for q in json.loads(rel(1866,'proof.xz')):
    k=frame(q);assert k not in a and q['expandedDigest']==scope[k]['expandedDigest']
    a[k]={}
    for u,v,f,x,role,_,_,shifts in q['accepted']:
        assert f in allowed and not any(shifts)
        if f=='REGION.type':
            assert v-u==1 and x in ('S','V')
            t='c'
        else:
            assert v-u==2 and x==0
            t='p'
        assert (u,v) not in a[k]
        a[k][u,v]=f,t,role
for h,s,i,rows in json.loads(rel(1866,'delta.json')):
    k=h,s,i
    for u,v,name,n,flag in rows:
        f,t,role=a[k].pop((u,v))
        assert name==role and n==1866 and flag=='plain'
        off[k].append((u,v,f,t,n))
assert set(a)==set(scope) and all(not v for v in a.values())

b={}
for h,s,i,sd,ed,rows in json.loads(rel(1869,'original.json.xz'))['frames']:
    k=h,s,i
    assert k not in b and (sd,ed)==(scope[k]['streamDigest'],scope[k]['expandedDigest'])
    b[k]={u:(f,x) for _,f,u,x,_ in rows}
    assert len(b[k])==len(rows)
for h,s,i,ed,rows in json.loads(rel(1869,'delta.json.xz')):
    k=h,s,i
    assert ed==scope[k]['expandedDigest']
    for u,v,name,n,flag in rows:
        f,x=b[k].pop(u)
        assert x in (43,45) and v-u==1 and n==1869 and flag=='plain'
        assert name=='local'+f+'.sense.literal'+('Plus' if x==43 else 'Minus')+'Octet'
        off[k].append((u,v,f+'.sense','c',n))
assert all(not v for v in b.values())

before=Counter(); after=Counter(); used=Counter(); fields=Counter(); seen=set()
with out.open('x') as f:
    for h,s,i,rows in map(json.loads,prior.splitlines()):
        k=h,s,i; assert k in scope and k not in seen
        seen.add(k)
        offered=sorted(off[k])
        assert all(x[1]<=y[0] for x,y in zip(offered,offered[1:]))
        assert rows==sorted(rows) and all(x[1]<=y[0] for x,y in zip(rows,rows[1:]))
        start=[x[0] for x in rows]
        C=defaultdict(list)
        for u,v,field,fmt,n in offered:
            j=bisect_right(start,u)-1
            assert j>=0 and rows[j][0]<=u<v<=rows[j][1] and rows[j][2:]==[field,fmt],(k,u,v,field,fmt)
            C[j].append((u,v));used[n]+=v-u;fields[field+'|'+fmt]+=v-u
        left=[]
        for j,(u,v,field,fmt) in enumerate(rows):
            before[field+'|'+fmt]+=v-u
            cursor=u
            for a0,b0 in C[j]:
                if cursor<a0:left.append([cursor,a0,field,fmt])
                cursor=b0
            if cursor<v:left.append([cursor,v,field,fmt])
        for u,v,field,fmt in left:after[field+'|'+fmt]+=v-u
        f.write(json.dumps([*k,left],separators=(',',':'))+'\n')
assert seen==scope.keys() and len(seen)==289 and dict(before)==summary['remainingByDeclaredField']
assert used=={1866:3642,1869:1887} and sum(before.values())-sum(used.values())==sum(after.values())
print(json.dumps(dict(before=sum(before.values()),remaining=sum(after.values()),frameCount=len(seen),priorSHA256=digest,
    residualSHA256=sha256(out.read_bytes()).hexdigest(),addedByExperiment=used,addedByDeclaredField=fields,
    remainingByDeclaredField=after),sort_keys=True,separators=(',',':')))
