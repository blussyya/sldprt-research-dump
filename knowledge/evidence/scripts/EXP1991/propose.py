"""Advance exact point and FACE-directed normal fields without reusing earlier atlas spans."""
from collections import defaultdict,Counter
from hashlib import sha256
import json,lzma,sys
from pathlib import Path

S,P,C,A=map(Path,sys.argv[1:])
Q=json.loads(C.read_bytes())
prior={
    1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
    1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
    1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4',
    1941:'bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d',
    1946:'79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e'}
earlier=defaultdict(list)
for e,h0 in prior.items():
    f=S/f'EXP{e}'/'delta.json'
    if f.is_file():b=f.read_bytes()
    else:b=lzma.decompress(f.with_suffix('.json.xz').read_bytes())
    assert sha256(b).hexdigest()==h0
    for h,i,j,s in json.loads(b):
        assert j is None
        earlier[h[:8],i].extend((a,z)for a,z,*_ in s)
chosen={(h,i,a,z):checks for h,c,i,a,z,left,right,checks in Q['checks'] if z-a==332 and left and right}
assert len(chosen)==4
out=defaultdict(list);counts=Counter()
for p in json.loads(P.read_bytes()):
    h,i=p['file'],p['stream'];a,z=p['gap'];x=p['poseAt']
    strict=[q for q in p['matches'] if q['pointBitExact'] and q['oppositeBitExact']]
    if z-a!=332:
        assert not strict and z-a==608
        counts['withheld width 608 comparisons']+=1
        continue
    assert chosen.pop((h,i,a,z))==[[104,True,[]]]
    assert x==a+104 and x+48<=z and p['code']==12000 and p['config']==0
    assert strict and all(q['faceSense']=='-' and q['planeSense']=='+' and not q['normalBitExact'] for q in strict)
    assert p['shiftExact']==0 and p['shiftedMatches']==0 and not p['refused']
    assert all(y<=x or x+48<=q for q,y in earlier[h[:8],i])
    counts['exact FACE occurrences']+=len(strict)
    counts['wrong-name exact occurrences']+=p['otherBit']
    out[h[:8],i]+=[[x,x+24,'shortPrecedingPlane.originMetresLE64',1991,'outside'],
                   [x+24,x+48,'shortPrecedingPlane.faceDirectedNormalLE64',1991,'outside']]
assert not chosen and counts['exact FACE occurrences']==50 and counts['wrong-name exact occurrences']==30
L=[]
for (h,i),r in sorted(out.items()):
    r.sort()
    assert all(x[1]<=y[0] for x,y in zip(r,r[1:]))
    L.append([h,i,None,r])
assert sum(z-a for h,i,j,r in L for a,z,*_ in r)==192
d=json.dumps(L,separators=(',',':'))+'\n'
A.write_text(json.dumps(dict(sha256=sha256(d.encode()).hexdigest(),counts=counts),sort_keys=True,separators=(',',':'))+'\n')
print(d,end='')
