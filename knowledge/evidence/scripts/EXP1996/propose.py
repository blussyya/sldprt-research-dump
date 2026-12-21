"""Index the scoped exact literal box corner, not the native face."""
from collections import defaultdict,Counter
from hashlib import sha256
import json,lzma
from pathlib import Path
import sys

S,C,W,N,A=map(Path,sys.argv[1:])
scope={}
for h,c,i,a,z in json.loads(W.read_bytes())['rows']:
    assert (h,c,i,a,z) not in scope
    scope[h,c,i,a,z]=(a,z)
assert len(scope)==57
old={
    1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
    1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
    1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4',
    1941:'bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d',
    1946:'79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e',
    1990:'1f2143324abb5d6aef09d00be8bb7bc0679fbde71902d5df19ceb16261adf918',
    1991:'f9de29e164bd7d966711b37c803cbf8acdefc537c5697ef5a23aa8ba828eff9e'}
mapped=defaultdict(list)
for n,h0 in old.items():
    q=S/f'EXP{n}'/'delta.json'
    b=q.read_bytes() if q.is_file() else lzma.decompress(q.with_suffix('.json.xz').read_bytes())
    assert sha256(b).hexdigest()==h0
    for h,i,j,r in json.loads(b):
        assert j is None
        mapped[h[:8],i].extend((a,z)for a,z,*_ in r)
rows=json.loads(C.read_bytes())
native={(r['file'],r['stream'],tuple(r['gap'])):r for r in json.loads(N.read_bytes())}
assert len(native)==57 and rows['counts']['exact evaluation words']==57 and rows['counts']['exact rational source values']==50
X=defaultdict(list)
stats=Counter()
for q in rows['checks']:
    h,c,i,a,z=(q['file'],q['code'],q['stream'],*q['gap'])
    assert scope.pop((h,c,i,a,z))==(a,z)
    n=native.pop((h,i,(a,z)))
    assert not n['matches'] and n['stats']['rightFullName']==0 and n['rfSHA256']==q['rfSHA256']
    for k,v in n['stats'].items():stats['native '+k]+=v
    at=q['pointAt']
    assert a+24<=at and at+24<z and q['poseAt']==z+24 and q['exactInverseBits'] and not any(q['alternate']) and not any(q['shifted'])
    assert q['rightLinkAt']>q['boxEnd'] and len(q['rightLink'])==3
    stats['different left/right contexts']+=q['rightLink'][:2]!=[q['leftFeature'],q['leftStamp']]
    stats['exact dyadic']+=q['rationalExact']
    assert all(z0<=at or a0>=at+24 for a0,z0 in mapped[h[:8],i])
    X[h[:8],i].append([at,at+24,'literalFacePlaneBox.partSpaceMinXMaxYCornerLE64',1996,'outside'])
assert not native and not scope and stats['different left/right contexts']==9
L=[]
for (h,i),s in sorted(X.items()):
    s.sort();assert all(a[1]<=b[0]for a,b in zip(s,s[1:]))
    L.append([h,i,None,s])
assert sum(z-a for h,i,j,s in L for a,z,*_ in s)==1368
d=json.dumps(L,separators=(',',':'))+'\n'
A.write_text(json.dumps(dict(sha256=sha256(d.encode()).hexdigest(),counts=stats,bytes=1368,streams=len(L),parts=len({h for h,i,j,s in L})),
                        sort_keys=True,separators=(',',':'))+'\n')
print(d,end='')
