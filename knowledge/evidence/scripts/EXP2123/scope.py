import json
import lzma
from collections import defaultdict
from pathlib import Path
import sys

p=Path(sys.argv[1])
coh=json.loads(lzma.open(p/'EXP2101/proof.json.xz').read())
sc=json.loads(lzma.open(p/'EXP1670/scope.json.xz').read())
by={(r['h'],r['stream'],r['frame']):r for r in sc}
prior=json.load(open(p/'EXP2107/delta.json')); patches=defaultdict(list)
for h,i,f,rr in prior:
    for a,b,*_ in rr:patches[h,i,f].append((a,b))
out=[]
for h,i,f,d,rr in coh['scope']:
    key=h,i,f
    s=by[key]
    items={}
    for a,b,uv,order,curve,comp,chart,n in rr:
        ref=[uv,order,curve,comp,chart,n]
        x=items.setdefault(curve,{'record':ref,'coarse':[]})
        assert x['record']==ref
        x['coarse'].append([a,b])
    for x in items.values():
        x['currentCoarseBytes']=sum(b-a for a,b in x['coarse'])-sum(
            min(b,v)-max(a,u) for a,b in x['coarse'] for u,v in patches.get(key,[]) if a<v and u<b)
        assert x['currentCoarseBytes']>0
    out.append(dict(scope=s,expandedDigest=d,records=sorted(items.values(),key=lambda x:x['record'][2])))
assert sum(r['currentCoarseBytes'] for item in out for r in item['records'])==70784
print(json.dumps(out,sort_keys=True,separators=(',',':')))
