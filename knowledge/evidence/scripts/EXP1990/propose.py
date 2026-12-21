from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

e,scope,proof=map(Path,sys.argv[1:])
source={(h,i,c,a,z)for h,i,c,a,z,*_ in json.loads(scope.read_bytes())["rows"]}
H=defaultdict(list)
for h,i,c,a,z in source:
    H[h[:8],i].append((a,z))
assert len(source)==211
for n,digest in {
    1908:"e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f",
    1921:"3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567",
    1934:"bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4",
    1941:"bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d",
    1946:"79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e",
}.items():
    p=e/f"EXP{n}"/("delta.json.xz" if n==1908 else "delta.json")
    data=p.read_bytes()
    if n==1908:
        data=lzma.decompress(data)
    assert sha256(data).hexdigest()==digest
    for h,i,j,intervals in json.loads(data):
        assert j is None
        for a,z in H.get((h,i),()):
            assert all(b0<=a or z<=a0 for a0,b0,*_ in intervals)

out=defaultdict(list)
data=json.loads(proof.read_bytes())
for h,i,c,a,v,width,independent,source_shift,copy_shift in data["matches"]:
    assert (h,i,c,a,a+130) in source
    if not independent:
        continue
    assert independent==width and source_shift==copy_shift==0
    role="pmiMatchedIntegerAsLE64" if width==4 else "pmiMatchedFloatingLE64"
    for q in (94,118):
        out[h[:8],i].append([a+q,a+q+8,"dimensionDisplayGap."+role,1990,"outside"])
delta=[[h,i,None,sorted(spans)] for (h,i),spans in sorted(out.items())]
assert sum(z-a for h,i,j,spans in delta for a,z,*_ in spans)==208
assert all(x[1]<=y[0] for h,i,j,spans in delta for x,y in zip(spans,spans[1:]))
print(json.dumps(delta,separators=(",",":")))
