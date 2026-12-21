from collections import defaultdict
from hashlib import sha256
import json,lzma,sys
from pathlib import Path
p,sc,s=map(Path,sys.argv[1:])
q={(h,c,i,a,z) for h,c,i,a,z in json.load(sc.open())['rows']}
assert len(q)==65 and sum(z-a for h,c,i,a,z in q)==35675
prior={1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567',
1934:'bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4',
1941:'bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d'}
for n,h0 in prior.items():
    f=s/f'EXP{n}'/('delta.json.xz' if n==1908 else 'delta.json')
    raw=f.read_bytes()
    if n==1908:raw=lzma.decompress(raw)
    assert sha256(raw).hexdigest()==h0
    for h,i,j,sp in json.loads(raw):
        assert j is None
        for file,c,k,a,z in q:
            if (file[:8],k)==(h,i):assert all(y<=a or x>=z for x,y,*_ in sp)
R=defaultdict(list)
for row in json.load(p.open()):
    v=row.get('witnesses')
    if v is None:continue
    h,c,i,a,z=(row[k] for k in ('h','c','i','a','z'))
    assert (h,c,i,a,z) in q and row['rightChecked'] and row['feature'] in (98,110)
    assert a+89<=z and row['bodyAtom']==101 and row['bodyModifier']==80
    assert not any(v['shifts']) and not any(v['wrongRadiusFits']) and not v['wrongAngleFits']
    assert max(v['residual'])<=1e-9 and max(v['nativeAngles'])<=1e-9
    R[h[:8],i]+=[[a+9,a+57,'legacyBend.checkedAngleDirectionPairLE64',1946,'outside'],
                [a+57,a+89,'legacyBend.outerRadiusVectorPairMetresLE64',1946,'outside']]
delta=[]
for (h,i),r in sorted(R.items()):
    r.sort()
    assert all(x[1]<=y[0] for x,y in zip(r,r[1:]))
    delta.append([h,i,None,r])
assert len(delta)==2 and sum(z-a for h,i,j,r in delta for a,z,*_ in r)==320
print(json.dumps(delta,separators=(',',':')))
