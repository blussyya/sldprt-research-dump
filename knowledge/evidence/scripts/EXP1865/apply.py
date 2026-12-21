"""Join proved FIN pointers and SP_CURVE sense octets to exact prior fields."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
def read(n,name):
    q=p/f'EXP{n}'
    values={f:h for h,f in [line.split(maxsplit=1) for line in (q/'SHA256SUMS').read_text().splitlines()]}
    b=(q/name).read_bytes()
    assert sha256(b).hexdigest()==values[name]
    return lzma.decompress(b) if name.endswith('.xz') else b

raw=read(1860,'residual.ndjson.xz')
before_proof=json.loads(read(1860,'summary.json'))
assert sha256(raw).hexdigest()==before_proof['residualSHA256']=='c343f086189a890c66fc0c89ebf457c1f5825d389eb7af58344b061fc86435ee'
scope={}
for f in json.load(lzma.open(p/'EXP1670/proof.json.xz'))['frames']:
    k=tuple(f[x] for x in ('h','stream','frame'))
    assert k not in scope
    scope[k]=f
original=json.loads(read(1862,'final-proof.xz'))
accepted={}
for f in original:
    k=tuple(f[x] for x in ('h','stream','frame'))
    assert k in scope and k not in accepted
    accepted[k]={(a,z):[field,role] for a,z,field,_,role,_,shift in f['accepted'] if not any(shift)}
    assert len(accepted[k])==len(f['accepted'])
assert set(accepted)==set(scope)
offers=defaultdict(list)
for h,s,i,rows in json.loads(read(1862,'delta.json')):
    k=h,s,i
    for a,z,label,e,state in rows:
        field,role=accepted[k].pop((a,z))
        assert z-a==2 and label=='localFIN.'+role and e==1862 and state=='plain'
        assert field in {'FIN.'+x for x in ('backward','forward','loop','curve','vertex')}
        offers[k].append((a,z,field,'p',e))
assert all(not x for x in accepted.values())
for h,s,i,ed,rows in json.loads(read(1863,'delta.json.xz')):
    k=h,s,i
    assert scope[k]['expandedDigest']==ed
    for a,z,label,e,state in rows:
        assert z==a+1 and label in ('localSP_CURVE.sense.literalPlusOctet','localSP_CURVE.sense.literalMinusOctet')
        assert e==1863 and state=='plain'
        offers[k].append((a,z,'SP_CURVE.sense','c',e))
before=Counter();after=Counter();used=Counter();fields=Counter();seen=set()
with out.open('x') as f:
    for h,s,i,rows in map(json.loads,raw.splitlines()):
        k=h,s,i
        assert k in scope and k not in seen
        seen.add(k)
        assert rows==sorted(rows) and all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
        P=sorted(offers[k]); assert all(a[1]<=b[0] for a,b in zip(P,P[1:]))
        starts=[a for a,z,*_ in rows]
        uses=defaultdict(list)
        for a,z,name,kind,e in P:
            assert 0<=a<z<=scope[k]['bytes']
            j=bisect_right(starts,a)-1
            assert j>=0 and rows[j][0]<=a<z<=rows[j][1] and rows[j][2:]==[name,kind],(k,a,z,name,kind)
            uses[j].append((a,z))
            used[e]+=z-a
            fields[name+'|'+kind]+=z-a
        remaining=[]
        for j,(a,z,name,kind) in enumerate(rows):
            before[name+'|'+kind]+=z-a
            start=a
            for u,v in uses[j]:
                if start<u:remaining.append([start,u,name,kind])
                start=v
            if start<z:remaining.append([start,z,name,kind])
        for a,z,name,kind in remaining:after[name+'|'+kind]+=z-a
        f.write(json.dumps([h,s,i,remaining],separators=(',',':'))+'\n')
assert set(scope)==seen and len(seen)==289
assert dict(before)==before_proof['remainingByDeclaredField']
assert used=={1862:11828,1863:2462}
assert sum(before.values())-sum(used.values())==sum(after.values())
print(json.dumps(dict(before=sum(before.values()),remaining=sum(after.values()),frameCount=len(seen),
                      priorSHA256=before_proof['residualSHA256'],residualSHA256=sha256(out.read_bytes()).hexdigest(),
                      addedByExperiment=used,addedByDeclaredField=fields,remainingByDeclaredField=after),
                 sort_keys=True,separators=(',',':')))
