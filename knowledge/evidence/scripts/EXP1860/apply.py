"""Check and subtract only the new exact BODY roster header slots."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
def src(n,name):
    d=p/f'EXP{n}'
    expected={f:h for h,f in [line.split(maxsplit=1) for line in (d/'SHA256SUMS').read_text().splitlines()]}
    v=(d/name).read_bytes()
    assert sha256(v).hexdigest()==expected[name]
    return lzma.decompress(v) if name.endswith('.xz') else v

prior=src(1856,'residual.ndjson.xz')
summary=json.loads(src(1856,'summary.json'))
h=sha256(prior).hexdigest()
assert h==summary['residualSHA256']=='21a40affb63846b9eb0d24c834603f7c780fb378e4f039bbcc8ecb08a030e159'
head=json.loads(src(1857,'original-proof.xz'))['frames']
delta=json.loads(src(1857,'delta.json'))
before=Counter(); after=Counter(); added=Counter()
keys=set(); offers={}
kind={'owner':'p','next':'p','previous':'p','finger_block':'p','list_block':'p','list_type':'u',
      'list_length':'d','block_length':'d','n_entries':'d','next_block':'p'}
size={'u':1,'d':4,'p':2}
for r,row in zip(head,delta,strict=True):
    key=tuple(r[k] for k in ('h','stream','frame'))
    assert key==tuple(row[:3]) and key not in offers and len(r['head'])==len(row[-1])==10
    X={}
    for _,field,a,z,_,role,shifts in r['head']:
        k=kind[field]
        name=('POINTER_LIS_BLOCK.' if field in ('n_entries','next_block') else 'LIST.')+field
        assert z-a==size[k] and not any(x and y for _,x,y in shifts)
        assert (a,z) not in X
        X[a,z]=name,k,'localAttributeRoster.'+role
    assert all((a,z) in X and X[a,z][2]==label and e==1857 and state=='plain'
               for a,z,label,e,state in row[-1])
    offers[key]=X
with out.open('x') as f:
    for h,s,i,rows in map(json.loads,prior.splitlines()):
        k=h,s,i; assert k not in keys
        keys.add(k); T=offers.pop(k)
        inside=defaultdict(list)
        starts=[x for x,z,*_ in rows]
        assert rows==sorted(rows) and all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
        for (a,z),(field,fmt,_) in T.items():
            j=bisect_right(starts,a)-1
            assert j>=0 and rows[j][0]<=a<z<=rows[j][1] and rows[j][2:]==[field,fmt],(k,a,z,field,fmt)
            inside[j].append([a,z])
            added[field+'|'+fmt]+=z-a
        after_rows=[]
        for j,(a,z,field,fmt) in enumerate(rows):
            old_start=a; tag=field+'|'+fmt
            before[tag]+=z-a
            for u,v in sorted(inside[j]):
                assert old_start<=u<v<=z
                if old_start<u:after_rows.append([old_start,u,field,fmt])
                old_start=v
            if old_start<z:after_rows.append([old_start,z,field,fmt])
        for a,z,k0,fmt in after_rows:after[k0+'|'+fmt]+=z-a
        f.write(json.dumps([h,s,i,after_rows],separators=(',',':'))+'\n')
assert not offers and len(keys)==289 and dict(before)==summary['remainingByDeclaredField']
assert sum(added.values())==7225 and sum(before.values())-sum(after.values())==sum(added.values())
print(json.dumps(dict(before=sum(before.values()),remaining=sum(after.values()),frameCount=len(keys),
                      priorSHA256=summary['residualSHA256'],residualSHA256=sha256(out.read_bytes()).hexdigest(),
                      addedByDeclaredField=added,remainingByDeclaredField=after),sort_keys=True,separators=(',',':')))
