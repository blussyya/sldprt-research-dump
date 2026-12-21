"""Verify exact root and sampled chart placement ranges in the same frame ledger."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
def read(n,name):
    folder=p/f'EXP{n}'
    checks={f:h for h,f in [line.split(maxsplit=1) for line in (folder/'SHA256SUMS').read_text().splitlines()]}
    raw=(folder/name).read_bytes()
    assert sha256(raw).hexdigest()==checks[name]
    return lzma.decompress(raw) if name.endswith('.xz') else raw

old=read(1870,'residual.ndjson.xz')
summary=json.loads(read(1870,'summary.json'))
assert sha256(old).hexdigest()==summary['residualSHA256']=='ded85618ae549e646c03165a836581e9bd941450ecd54f056d9e915d417b36d0'
scope={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(p/'EXP1670/proof.json.xz'))['frames']}
short={(h[:8],i,j):(h,i,j) for h,i,j in scope}
assert len(scope)==len(short)==289

A={}
for r in json.loads(read(1871,'final-proof.xz')):
    k=tuple(r[n] for n in ('h','stream','frame'))
    assert k not in A and k in scope
    assert all(r[f]==scope[k][f] for f in ('expandedDigest','streamDigest','code','config'))
    A[k]={}
    for a,b,field,_,role,_,shifts in r['accepted']:
        assert not any(shifts) and field=='BODY.attribute_chains' and b-a==2
        assert (a,b) not in A[k]
        A[k][a,b]=role
add=defaultdict(list)
for h,s,i,rows in json.loads(read(1871,'delta.json')):
    k=h,s,i
    for a,b,label,n,flag in rows:
        assert A[k].pop((a,b))==label and n==1871 and flag=='plain'
        add[k].append((a,b,'BODY.attribute_chains','p',n))

records=defaultdict(list)
for h,i,j,c,z,g,a,b,w,fail in json.loads(read(1878,'audit.json'))['records']:
    assert all(w) and not fail and (b-a)%32==0
    seen={a+32*r+8*col for col,l in enumerate(w) for r,_,_ in l}
    records[h,i,j].append((a,b,seen))
for h,i,j,rows in json.loads(read(1878,'delta.json')):
    k=h,i,j
    assert k in short
    for a,b,label,n,flag in rows:
        assert b-a==8 and n==1878 and flag=='plain'
        [g]=[g for g in records[k] if g[0]<=a<b<=g[1] and a not in g[2]]
        u,c=divmod((a-g[0])//8%4,2)
        assert (a-g[0])%8==0 and label==f'intersectionData.sampledSupport{u}Component{c}BE64'
        add[short[k]].append((a,b,'INTERSECTION_DATA.values','f',n))

assert set(A)==set(scope) and not any(A.values())
before=Counter(); after=Counter(); used=Counter(); seen=set()
with out.open('x') as f:
    for h,i,j,rows in map(json.loads,old.splitlines()):
        k=h,i,j; assert k not in seen and k in scope; seen.add(k)
        P=sorted(add[k]);assert all(a[1]<=b[0] for a,b in zip(P,P[1:]))
        starts=[x for x,*_ in rows]
        assert rows==sorted(rows) and all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
        within=defaultdict(list)
        for a,b,field,fmt,n in P:
            v=bisect_right(starts,a)-1
            assert v>=0 and rows[v][0]<=a<b<=rows[v][1] and rows[v][2:]==[field,fmt],(k,a,b,field,fmt)
            within[v].append((a,b));used[n]+=b-a
        left=[]
        for idx,(a,b,g,t) in enumerate(rows):
            before[g+'|'+t]+=b-a
            c=a
            for x,z in within[idx]:
                if c<x:left.append([c,x,g,t])
                c=z
            if c<b:left.append([c,b,g,t])
        for a,b,g,t in left:after[g+'|'+t]+=b-a
        f.write(json.dumps([h,i,j,left],separators=(',',':'))+'\n')
assert seen==scope.keys() and dict(before)==summary['remainingByDeclaredField']
assert used=={1871:578,1878:1504}
assert sum(before.values())-sum(used.values())==sum(after.values())
print(json.dumps(dict(before=sum(before.values()),remaining=sum(after.values()),frameCount=len(seen),
    priorSHA256=summary['residualSHA256'],residualSHA256=sha256(out.read_bytes()).hexdigest(),
    addedByExperiment=used,remainingByDeclaredField=after),sort_keys=True,separators=(',',':')))
