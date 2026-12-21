from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1])
def read(n,name):
    p=s/f"EXP{n}";b=(p/name).read_bytes()
    H={f:h for h,f in (line.split(maxsplit=1)for line in (p/"SHA256SUMS").read_text().splitlines())}
    h=sha256(b).hexdigest()
    assert H[name]==h
    return json.loads(lzma.decompress(b)if name.endswith(".xz")else b),h
prior,base=read(1994,"counts.json")
fits=defaultdict(list);adds={};inputs={"EXP1994/counts.json":base}
for n,name,expected in ((1996,"delta.json",1368),(1998,"delta.json.xz",18564)):
    delta,h=read(n,name)
    inputs[f"EXP{n}/{name}"]=h
    C=Counter()
    for f,i,j,intervals in delta:
        assert j is None
        for a,z,k,e,before in intervals:
            assert e==n and a<z and before=="outside"
            C[k]+=z-a
            fits[f,i].append((a,z))
    assert sum(C.values())==expected
    adds[str(n)]=C
assert all(x[1]<=y[0]for z in fits.values()for x,y in zip(sorted(z),sorted(z)[1:]))
N=sum(v for c in adds.values()for v in c.values())
T=prior["remainingBytes"]["extracted"]-N
R=prior["remainingResolvedFeatures"]-N
assert (N,T,R)==(19932,6670825,3703518)
print(json.dumps(dict(deltaSources=inputs,newExtractedBytes=N,addedLabels=adds,remainingResolvedFeatures=R,
       remainingBytes=dict(extracted=T,expanded=prior["remainingBytes"]["expanded"]),
       extractedExplicitUnknown=prior["extractedExplicitUnknown"],expandedExplicitUnknown=prior["expandedExplicitUnknown"]),
       sort_keys=True,separators=(",",":")))
