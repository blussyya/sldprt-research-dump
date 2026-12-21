from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import json
import lzma
import sys

root=Path(sys.argv[1])
source=json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((root/'EXP1589').glob('proof.part??.xz')))))
current=json.load(sys.stdin)
assert len(source)==len(current)==1214
groups=defaultdict(Counter)
distinct=defaultdict(Counter)
versions=defaultdict(Counter)
examples={}
files=[]
classes=['literal exact control','literal mismatch excludes','literal mismatch overlaps']
for old,new in zip(source,current,strict=True):
    keys=['h','group','config','code','solidBodies','ambiguousBodies']
    assert all(old[k]==new[k] for k in keys)
    g=new['group']
    c=new['count']
    m=new['distinct']
    n=sum(c.get(k,0) for k in classes)
    assert n==sum(c.get(k,0) for k in ['checked with alternate FIN curve','checked without alternate FIN curve'])
    assert c.get('candidate direct CYLINDER',0)==n+sum(c.get(k,0) for k in [
        'different nonnull CYLINDER owner','null or omitted CYLINDER owner',
        'own referenced POINT or reciprocal owner unproved','nonfinite extreme, zero axis or nonpositive radius'])
    assert 0<=sum(m.get(k,0) for k in classes)<=n
    for label in ('excluded outside','excluded inside'):
        assert m.get(label,0)<=c.get(label,0)
    groups[g].update(c)
    groups[g].update({'sourceFiles':1,'filesWithCheckedUses':int(n>0),'distinctSurfaces':new['surfaces'],'distinctPoints':new['points']})
    distinct[g].update(m)
    versions[g,new['code']].update(c)
    if n:files.append([new['h'],g,new['config'],new['code'],*[c.get(k,0) for k in classes],*[m.get(k,0) for k in classes]])
    for k,w in new['witness'].items():
        if g+':'+k not in examples:
            examples[g+':'+k]=[new['h'],new['config'],new['code'],w]
out=dict(uses=groups,distinct=distinct,versions=[[g,c,v] for (g,c),v in sorted(versions.items())],
         files=files,cases=examples,
         scopeDigest=sha256(json.dumps(current,separators=(',',':'),sort_keys=True).encode()).hexdigest())
print(json.dumps(out,separators=(',',':'),sort_keys=True))
