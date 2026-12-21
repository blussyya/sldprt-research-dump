from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,sys

s=Path(sys.argv[1])
def read(exp,name):
    p=s/f"EXP{exp}"
    b=(p/name).read_bytes()
    digest=sha256(b).hexdigest()
    manifest={n:h for h,n in (l.split(maxsplit=1)for l in (p/"SHA256SUMS").read_text().splitlines())}
    assert manifest[name]==digest
    return json.loads(b),digest
prior,base=read(1946,"counts.json")
index=defaultdict(list); inputs={}; changes={}
for n,expect in ((1990,208),(1991,192)):
    raw,digest=read(n,"delta.json")
    inputs[f"EXP{n}/delta.json"]=digest
    C=Counter()
    for h,i,j,spans in raw:
        assert j is None
        for a,z,k,proof,before in spans:
            assert a<z and before=="outside" and proof==n
            index[h,i].append((a,z))
            C[k]+=z-a
    assert sum(C.values())==expect
    changes[str(n)]=C
assert all(a[1]<=b[0]for r in index.values() for a,b in zip(sorted(r),sorted(r)[1:]))
delta=sum(n for group in changes.values()for n in group.values())
n=prior["remainingResolvedFeatures"]-delta
physical=prior["remainingBytes"]["extracted"]-delta
assert (delta,n,physical)==(400,3723450,6690757)
net,_=read(1990,"net.json")
assert net["inputFiles"]==940 and net["counts"]["bounded"]==310 and net["counts"]["matchingWidth4"]==97
out=dict(extractedNewBytes=delta,changedLabels=changes,ledgerBaseSHA256=base,inputs=inputs,
         remainingResolvedFeatures=n,remainingBytes=dict(expanded=prior["remainingBytes"]["expanded"],extracted=physical),
         extractedExplicitUnknown=prior["extractedExplicitUnknown"],expandedExplicitUnknown=prior["expandedExplicitUnknown"],
         netDimensionOrdinaryRFFilesRead=940)
print(json.dumps(out,sort_keys=True,separators=(",",":")))
