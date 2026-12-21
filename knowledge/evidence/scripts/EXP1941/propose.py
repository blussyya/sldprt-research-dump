from collections import defaultdict
from hashlib import file_digest,sha256
from pathlib import Path
import json,lzma,sys
p,index,s=map(Path,sys.argv[1:])
with index.open('rb') as f:assert file_digest(f,'sha256').hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
old={(h,i,a,z,l,k) for h,i,c,a,z,l,k,n in json.load(index.open())['rows']}
prior=defaultdict(list)
for n,expected in {
 1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
 1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
 1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4'}.items():
    f=s/f'EXP{n}'/('delta.json.xz' if n==1908 else 'delta.json')
    raw=f.read_bytes()
    if n==1908:raw=lzma.decompress(raw)
    assert sha256(raw).hexdigest()==expected
    for h,i,j,spans in json.loads(raw):
        assert j is None
        prior[h,i].extend(spans)
delta=defaultdict(list)
for x in json.load(p.open()):
    n=x['native'];t={tuple(v[:2])for q in n['main'] for v in q[2]}
    if t!={('face',x['expected'])} or any(n['shifts']):continue
    h,i,a=x['h'],x['i'],x['a'];left,right,l,k=x['bound']
    assert (h,i,left,right,l,k) in old and left<=a<a+2<=right
    assert x['a']!=x['anchor'][1] and x['c']==9000
    assert all(z<=a or start>=a+2 for start,z,*_ in prior[h[:8],i])
    suffix='endFace' if x['expected']==40 else 'fromSketch'
    delta[h[:8],i].append([a,a+2,'shortFaceName.'+suffix+'LocalClassTag',1941,'outside'])
out=[]
for (h,i),r in sorted(delta.items()):
    r.sort()
    assert all(a[1]<=b[0] for a,b in zip(r,r[1:]))
    out.append([h,i,None,r])
assert len(out)==32 and sum(len(r) for h,i,_j,r in out)==118
print(json.dumps(out,separators=(',',':')))
