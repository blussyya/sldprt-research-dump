"""Propose only declared literal null slots with verified distinct basis uses."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

inp, scripts, audit = map(Path,sys.argv[1:])
raw=lzma.decompress((scripts/'EXP1933/residual.ndjson.xz').read_bytes())
digest=sha256(raw).hexdigest()
assert digest=='676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64'
fields={'TRIMMED_CURVE.geometric_owner':'localTrimmedCurve.geometricOwnerLiteralNull',
        'TRIMMED_CURVE.attributes_groups':'localTrimmedCurve.attributesGroupsLiteralNull'}
L={}
for h,i,j,spans in map(json.loads,raw.splitlines()):
    assert len(h)==64 and (h,i,j) not in L
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    L[h,i,j]={(a,z,k) for a,z,k,t in spans if t=='p' and k in fields}
assert len(L)==289 and sum(map(len,L.values()))==1668
prior={}
for n,name,h0 in [(1955,'delta.json','f47e64a8d5b4f6ce305c20aaa4762d8c1bbc1408cd8789b62cd5cc78dfffc5e0'),
                  (1957,'delta.json.xz','c627011061354078fe555dc6b60d8be221301055c927e6faeaa4c2a9aca822ef')]:
    f=(scripts/f'EXP{n}'/name).read_bytes()
    if name.endswith('xz'):f=lzma.decompress(f)
    assert sha256(f).hexdigest()==h0
    for h,i,j,ranges in json.loads(f):
        prior.setdefault((h[:8],i,j),[]).extend((a,z) for a,z,*_ in ranges)
out=[]; seen=set();N=Counter();owners=Counter();rings=Counter()
for b in sorted(json.loads(inp.read_bytes()),key=lambda r:(r['h'],r['stream'],r['frame'])):
    h,i,j=b['h'],b['stream'],b['frame']; k=h,i,j
    assert k not in seen and k in L and not b.get('missing')
    seen.add(k)
    expected=L[k].copy()
    spans=[]
    for a,z,f,node,v,owner,target,body,ring,strong,incoming,shifts in b.get('checked',[]):
        expected.remove((a,z,f))
        assert z-a==2 and v==0 and incoming==0 and strong and ring[0] in (30,31,38,137)
        assert ring[1]=='uniqueBasisUse' and ring[2]>0 and ring[3] in (1,2)
        assert owner in ('BODY-list','BODY-root','EDGE','FIN') and body>0 and node>0
        assert not any(bound for raw,bound in shifts)
        assert all(z<=lo or hi<=a for lo,hi in prior.get((h[:8],i,j),[]))
        spans.append([a,z,fields[f],1961,'plain'])
        N[f]+=1
        N['shifted raw']+=sum(raw for raw,bound in shifts)
        if f.endswith('geometric_owner'):
            owners[owner]+=1
            rings[str(ring[0])+':'+str(ring[3])]+=1
    assert not expected
    if spans:
        spans.sort(); assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
        out.append([h[:8],i,j,spans])
assert seen==set(L)
assert all(N[k]==834 for k in fields)
result=json.dumps(out,separators=(',',':'))+'\n'
stats=dict(counts=N,owners=owners,basesAndTracedRingLengths=rings,frames=len(out),parts=len({x[0] for x in out}),
           previousLedgerSHA256=digest,deltaSHA256=sha256(result.encode()).hexdigest())
audit.write_text(json.dumps(stats,sort_keys=True,separators=(',',':'))+'\n')
print(result,end='')
