"""Propose only unlabeled finite triplets with a chart-level coordinate witness."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

path,root,rounded=map(Path,sys.argv[1:])
with path.open() as fio:
    raw=json.loads(fio.readline())
frames=json.load(lzma.open(root/'EXP1688/proof.json.xz'))['frames']
caps={(x['h'],x['stream'],x['frame']):x for x in frames}
short={(h[:8],s,f):(h,s,f) for h,s,f in caps}
assert len(short)==len(frames)==289
keys=('h','stream','frame')
old_exact=json.loads((root/'EXP1689/overlay.json').read_bytes())
b=rounded.read_bytes()
assert sha256(b).hexdigest()==(root/'EXP1744/delta.sha256').read_text().strip()
old_rounded=json.loads(b)
occupied=defaultdict(dict)
for tag,prior in [('earlier exact',old_exact),('earlier rounded',old_rounded)]:
    for h,i,j,rows in prior:
        frame=short[h,i,j]
        for a,z,role,*_ in rows:
            if role.startswith('intersectionChart.'):
                assert z-a==24 and a not in occupied[frame]
                occupied[frame][a]=(a,z,tag)
deltas=[];counts=Counter(); admitted={}
for fr in raw:
    k=tuple(fr[t] for t in keys)
    cap=caps[k]
    assert all(fr[x]==cap[x] for x in ('streamDigest','expandedDigest','offsets','code','config','bytes'))
    output=[]
    for r in fr['records']:
        admitted[(*k,r['curve'])]=r
        assert r['bounds'][1]-r['bounds'][0]==24*r['n']
        count=r['finiteRows']
        counts['all chart rows']+=r['n']
        if r['status']!='checked serialized coordinates':
            counts['chart rows without independent frame witness']+=r['n']
            continue
        counts['nonfinite/sentinel chart rows withheld']+=r['n']-len(count)
        for j in count:
            a=r['bounds'][0]+24*j
            if a in occupied[k]:
                counts[occupied[k].pop(a)[2]]+=1
                continue
            output.append([a,a+24,'localIntersectionChart.serializedSampleXYZTripletBE64',1771,'plain'])
            counts['new '+r['edge']['status']]+=1
    if output:
        output.sort()
        assert all(a[1]<=b[0] for a,b in zip(output,output[1:]))
        deltas.append([*k,output])
assert not any(occupied.values())
assert counts['all chart rows']==4423
for n in (1757,1761):
    f=json.load(lzma.open(root/f'EXP{n}'/'proof.json.xz'))
    for ff in f:
        for y in ff['rows']:
            a=y['archive'];k=(ff['h'],a['i'],a['j'],a['c'])
            if not y.get('point',{}).get('unroundedSplinePlane'):continue
            q=y['point']['unroundedSplinePlane']
            assert k in admitted and a['row'] in admitted[k]['finiteRows']
            if n==1757 and q.get('status')=='tested':
                assert not q['roundsToSavedXYZ']
                counts['bound EXP1757 chart rows with failed rounded spline reconstruction']+=1
            if n==1761 and y.get('ownership',{}).get('edge') in (5554,5848,6847):
                counts['EXP1761 exact-support conflicts kept as serialized chart role only']+=1
print(json.dumps(deltas,separators=(',',':')))
print(json.dumps(counts,sort_keys=True),file=sys.stderr)
