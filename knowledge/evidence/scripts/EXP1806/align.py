"""Validate qualified rounded-word locations without changing any prior coarse range."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

o,n,net_census,root,out=map(Path,sys.argv[1:])
O,N=[json.loads(p.read_bytes()) for p in (o,n)]
assert json.load(open(net_census))['complete']==1000
base=json.load(lzma.open(root/'EXP1689/proof.json.xz'))
frames={(f['h'],f['stream'],f['frame']):f for f in base['frames']}
records={(f['h'],f['stream'],f['frame'],r['curve']):r for f in base['frames'] for r in f['records']}
prep=json.loads((root/'EXP1774/proof.json').read_text())
pairs=json.loads((root/'EXP1778/proof.json').read_text())
row_covered={tuple(z[:4]) for z in prep['records']}
pair_covered={tuple(z[:4])+(z[6],) for z in pairs['records']}
assert len(row_covered)==68 and len(pair_covered)==37
spans=defaultdict(list); stats=Counter()
for x in O['rows']:
    h,i,j,code,r,s,t,k,x0,m,kind=x
    frame=frames[h,i,j]
    v=records[h,i,j,r]
    assert frame['code']==code and v['uvType']==4 and v['extraTupleCount']==0
    assert k==2*s+1 and v['surfaceOrder'][s][1]==kind and t<v['sampleCount']
    assert x0==v['dataRange'][0]+32*t+8*k and x0+8<=v['dataRange'][1]
    a=frame['candidateSpans']
    ii=bisect_right([q[1] for q in a],x0)
    key=h[:8],i,j,r
    if ii<len(a) and a[ii][0]<x0+8:
        stats['preservedEXP1689']+=1
        continue
    if key in row_covered:
        stats['preservedEXP1774']+=1
        continue
    if (*key,s) in pair_covered:
        stats['preservedEXP1778']+=1
        continue
    assert m and m==sorted(set(m)) and set(m)<=set(range(3))
    spans[h,i,j].append([x0,x0+8,f'compactIntersectionAxisSlot{s}.roundedSample',1806,'plain'])
    stats['proposal']+=1
assert sum(stats.values())==len(O['rows'])
delta=[]
for k,v in sorted(spans.items()):
    v.sort()
    assert all(x[1]<=y[0] for x,y in zip(v,v[1:]))
    delta.append([*k,v])
raw=(json.dumps(delta,separators=(',',':'))+'\n').encode()
out.write_bytes(raw)
print(json.dumps(dict(original=O['counts'],net=N['counts'],families={'original':O['families'],'net':N['families']},
    originalFrameCount=len({tuple(r[:3]) for r in O['rows']}),netFrameCount=len({tuple(r[:3]) for r in N['rows']}),
    originalSaveCodes=sorted({r[3] for r in O['rows']}),netSaveCodes=sorted({r[3] for r in N['rows']}),
    proposals=dict(stats),deltaSHA256=sha256(raw).hexdigest(),rawSHA256={p.name:sha256(p.read_bytes()).hexdigest() for p in (o,n,net_census)}),
    separators=(',',':'),sort_keys=True))

